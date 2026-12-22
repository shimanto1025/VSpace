from bisect import bisect_left
from itertools import accumulate


def rectangles(items, width, height):
    """Partition the long side near half the byte total at each division."""
    ordered = sorted(((index, size) for index, size in items if size > 0),
                     key=lambda item: -item[1])
    if not ordered or min(width, height) <= 0:
        return []
    sums = list(accumulate((size for _, size in ordered), initial=0))
    pending = [(0, len(ordered), 0., 0., float(width), float(height))]
    tiles = []
    while pending:
        start, end, x, y, w, h = pending.pop()
        if end - start == 1:
            tiles.append((ordered[start][0], x, y, w, h))
            continue
        midpoint = (sums[start] + sums[end]) / 2
        split = min(end - 1, bisect_left(sums, midpoint, start + 1, end))
        if split > start + 1 and midpoint - sums[split-1] < sums[split] - midpoint:
            split -= 1
        fraction = (sums[split] - sums[start]) / (sums[end] - sums[start])
        if w >= h:
            cut = w * fraction
            pending.extend([(split, end, x + cut, y, w - cut, h),
                            (start, split, x, y, cut, h)])
        else:
            cut = h * fraction
            pending.extend([(split, end, x, y + cut, w, h - cut),
                            (start, split, x, y, w, cut)])
    return tiles
