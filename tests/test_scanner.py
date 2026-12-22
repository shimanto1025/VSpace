import os
from pathlib import Path
from threading import Event

import pytest

from core.scanner import ScanCancelled, scan_directory


def test_hierarchy_metadata_and_totals(tmp_path):
    docs = tmp_path / "notes"
    docs.mkdir()
    (docs / "empty").mkdir()
    paper = docs / "paper.PDF"
    paper.write_bytes(b"x" * 8192)
    (tmp_path / "log.txt").write_bytes(b"y" * 6)
    (tmp_path / "emptyfile").touch()
    updates = []
    result = scan_directory(tmp_path, progress=updates.append)
    by_path = {result.relative_path(i): item for i, item in enumerate(result.entries)}
    assert result.files == 3 and result.directories == 2
    assert result.size == 8198
    assert by_path[Path("notes")].size == 8192
    assert by_path[Path("notes/empty")].size == 0
    file = by_path[Path("notes/paper.PDF")]
    assert file.modified_ns == paper.stat().st_mtime_ns and file.extension == ".pdf"
    assert result.categories["Documents"].size == 8198
    assert result.categories["Documents"].count == 2
    assert result.categories["Other"].count == 1
    assert result.relative_path(result.largest_files[0]) == Path("notes/paper.PDF")
    assert result.relative_path(result.largest_directories[0]) == Path("notes")
    assert updates[0].directory == str(tmp_path)
    assert result.completed.utcoffset() is not None


def test_top_five(tmp_path):
    for n in range(10):
        directory = tmp_path / str(n)
        directory.mkdir()
        (directory / "file").write_bytes(b"x" * n)
    result = scan_directory(tmp_path)
    for ranking in (result.largest_files, result.largest_directories):
        assert [result.entries[i].size for i in ranking] == [9, 8, 7, 6, 5]


def test_links_special_files_and_hard_links(tmp_path):
    folder = tmp_path / "folder"
    folder.mkdir()
    (folder / "loop").symlink_to(tmp_path, target_is_directory=True)
    data = folder / "data"
    data.write_bytes(b"abc")
    (folder / "alias").symlink_to(data)
    (folder / "broken").symlink_to(folder / "absent")
    os.link(data, tmp_path / "hard")
    os.mkfifo(tmp_path / "pipe")
    result = scan_directory(tmp_path)
    assert result.size == 6 and result.files == 2
    assert result.skipped_links == 3 and result.skipped_other == 1
    assert result.errors == 0
    with pytest.raises(OSError):
        scan_directory(folder / "loop")


def test_disappearing_entry(tmp_path, monkeypatch):
    path = tmp_path / "vanished"
    path.touch()
    original = os.scandir

    class VanishingIterator:
        def __init__(self, fd):
            self.items = original(fd)

        def __next__(self):
            item = next(self.items)
            if item.name == "vanished":
                path.unlink()
            return item

        def close(self):
            self.items.close()

    monkeypatch.setattr(os, "scandir", VanishingIterator)
    (tmp_path / "kept").write_bytes(b"safe")
    result = scan_directory(tmp_path)
    assert result.size == 4 and result.errors == 1
    assert "vanished" in result.error_samples[0]
    with pytest.raises(FileNotFoundError):
        scan_directory(path)


@pytest.mark.skipif(os.geteuid() == 0, reason="root bypasses permission bits")
def test_permission_denied(tmp_path):
    restricted = tmp_path / "restricted"
    restricted.mkdir()
    (restricted / "private.txt").write_text("private")
    restricted.chmod(0)
    try:
        result = scan_directory(tmp_path)
        assert result.errors == 1 and result.size == 0 and result.files == 0
        assert "restricted" in result.error_samples[0]
        with pytest.raises(PermissionError):
            scan_directory(restricted)
    finally:
        restricted.chmod(0o700)


def test_empty_and_cancelled_scan(tmp_path):
    result = scan_directory(tmp_path)
    assert result.size == result.directories == result.files == 0
    cancel = Event()
    with pytest.raises(ScanCancelled):
        scan_directory(tmp_path, cancel, lambda _: cancel.set())
    with pytest.raises(ScanCancelled):
        scan_directory(tmp_path, cancel)
