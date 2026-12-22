import os
import stat
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import datetime
from heapq import heappush, heappushpop
from pathlib import Path
from threading import Event
from time import monotonic

from core.storage_analyzer import CATEGORY, CategoryTotal, Entry, ScanResult

DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


class ScanCancelled(Exception):
    pass


@dataclass(frozen=True, slots=True)
class Progress:
    directory: str
    files: int
    directories: int
    size: int


@dataclass(slots=True)
class DirectoryCursor:
    fd: int
    iterator: Iterator[os.DirEntry]
    metadata: os.stat_result
    index: int

    @classmethod
    def open(cls, name, parent_fd, index):
        fd = os.open(name, DIR_FLAGS, dir_fd=parent_fd)
        try:
            metadata = os.fstat(fd)
            return cls(fd, os.scandir(fd), metadata, index)
        except BaseException:
            os.close(fd)
            raise

    def close(self):
        try:
            self.iterator.close()
        finally:
            os.close(self.fd)


def rank(heap: list[tuple[int, int]], size: int, index: int):
    item = (size, index)
    if len(heap) < 5:
        heappush(heap, item)
    else:
        heappushpop(heap, item)


def scan_directory(root: Path, cancel: Event | None = None,
                   progress: Callable[[Progress], None] | None = None) -> ScanResult:
    """Walk a Linux directory tree by descriptor, without following child links."""
    cancel = cancel if cancel is not None else Event()
    if cancel.is_set():
        raise ScanCancelled
    root = Path(root).absolute()
    first = DirectoryCursor.open(root, None, 0)
    result = ScanResult(root, [Entry(root.name, None, True, first.metadata.st_mtime_ns)])
    seen = {(first.metadata.st_dev, first.metadata.st_ino)}
    stack = [first]
    files_heap, dirs_heap = [], []
    total = 0
    next_update = 0.0
    try:
        while stack:
            if cancel.is_set():
                raise ScanCancelled
            cursor = stack[-1]
            parent = result.entries[cursor.index]
            if progress and monotonic() >= next_update:
                directory = str(root / result.relative_path(cursor.index))
                progress(Progress(directory, result.files, result.directories, total))
                next_update = monotonic() + 0.12
            try:
                item = next(cursor.iterator, None)
            except OSError as error:
                result.record_error(cursor.index, "", error)
                item = None
            if item is None:
                stack.pop().close()
                if parent.parent is not None:
                    result.entries[parent.parent].size += parent.size
                    rank(dirs_heap, parent.size, cursor.index)
                continue

            index = len(result.entries)
            try:
                info = item.stat(follow_symlinks=False)
                if stat.S_ISDIR(info.st_mode):
                    child = DirectoryCursor.open(item.name, cursor.fd, index)
                    identity = (child.metadata.st_dev, child.metadata.st_ino)
                    if identity in seen:
                        child.close()
                        result.repeated_dirs += 1
                        continue
                    stack.append(child)
                    seen.add(identity)
                    result.entries.append(Entry(item.name, cursor.index, True,
                                                child.metadata.st_mtime_ns))
                    result.directories += 1
                elif stat.S_ISREG(info.st_mode):
                    entry = Entry(item.name, cursor.index, False, info.st_mtime_ns, info.st_size)
                    result.entries.append(entry)
                    result.files += 1
                    total += entry.size
                    parent.size += entry.size
                    group = CATEGORY.get(entry.extension, "Other")
                    if group not in result.categories:
                        result.categories[group] = CategoryTotal()
                    category = result.categories[group]
                    category.count += 1
                    category.size += entry.size
                    rank(files_heap, entry.size, index)
                elif stat.S_ISLNK(info.st_mode):
                    result.skipped_links += 1
                else:
                    result.skipped_other += 1
            except OSError as error:
                result.record_error(cursor.index, item.name, error)
    finally:
        for cursor in reversed(stack):
            cursor.close()

    if cancel.is_set():
        raise ScanCancelled
    result.largest_files = [index for _, index in sorted(files_heap, reverse=True)]
    result.largest_directories = [index for _, index in sorted(dirs_heap, reverse=True)]
    result.completed = datetime.now().astimezone()
    return result
