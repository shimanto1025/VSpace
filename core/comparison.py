from dataclasses import dataclass

from core.storage_analyzer import ScanResult


@dataclass(frozen=True, slots=True)
class Change:
    path: str
    kind: str
    status: str
    before: int
    after: int

    @property
    def delta(self):
        return self.after - self.before


def compare(before: ScanResult, after: ScanResult) -> list[Change]:
    if before.root != after.root:
        raise ValueError("Choose two scans of the same folder.")
    old = {(str(before.relative_path(i)), e.is_directory): e.size
           for i, e in enumerate(before.entries) if i}
    changes = []
    for i, entry in enumerate(after.entries):
        if not i:
            continue
        path = str(after.relative_path(i))
        size = old.pop((path, entry.is_directory), None)
        if size == entry.size:
            continue
        status = "Added" if size is None else "Grew" if entry.size > size else "Shrank"
        changes.append(Change(path, "Folder" if entry.is_directory else "File",
                              status, size or 0, entry.size))
    changes.extend(Change(path, "Folder" if folder else "File", "Removed", size, 0)
                   for (path, folder), size in old.items())
    return sorted(changes, key=lambda c: (-abs(c.delta), c.path, c.kind))
