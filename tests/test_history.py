import csv
import sqlite3
from time import monotonic

import pytest
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QFileDialog

from app.database import HistoryStore
from core.comparison import compare
from core.scanner import scan_directory
from ui.main_window import MainWindow


def settle(window):
    deadline = monotonic() + 6
    while window.dashboard.scans.worker or window.history.worker:
        assert monotonic() < deadline
        QTest.qWait(10)


def test_snapshot_roundtrip_and_rollback(tmp_path):
    root = tmp_path / "input"
    root.mkdir()
    (root / "sample.txt").write_bytes(b"hello")
    scan = scan_directory(root)
    db = HistoryStore(tmp_path / "history.db")
    key = db.save(scan)
    assert HistoryStore(db.path).load(key) == scan
    with sqlite3.connect(db.path) as connection:
        connection.execute("CREATE TRIGGER fail BEFORE INSERT ON entries BEGIN "
                           "SELECT RAISE(ABORT, 'write failed'); END")
    with pytest.raises(sqlite3.DatabaseError):
        db.save(scan)
    assert [record.id for record in db.scans()] == [key]


def test_history_workflow(window, tmp_path, monkeypatch):
    root = tmp_path / "source"
    root.mkdir()
    folder = root / "nested"
    folder.mkdir()
    file = folder / "test.txt"
    file.write_bytes(b"old")
    (root / "empty").touch()
    (root / "shrinking").write_bytes(b"123456")
    window.dashboard.scans.start_scan(root)
    settle(window)
    first = window.dashboard.scans.result
    file.write_bytes(b"new content")
    (root / "empty").unlink()
    (root / "shrinking").write_bytes(b"123")
    (root / "added.csv").touch()
    window.dashboard.scans.start_scan(root)
    settle(window)
    second = window.dashboard.scans.result
    window.close()

    reopened = MainWindow(window.preferences, window.history.store.path)
    reopened.show()
    try:
        reopened.navigate("Scan History")
        settle(reopened)
        history = reopened.history
        assert history.selected.count() == 2
        history.compare_button.click()
        settle(reopened)
        before, after, changes = history.comparison
        assert (before, after) == (first, second)
        assert {(c.path, c.status, c.delta) for c in changes} == {
            ("empty", "Removed", 0), ("added.csv", "Added", 0),
            ("shrinking", "Shrank", -3), ("nested", "Grew", 8),
            ("nested/test.txt", "Grew", 8)}
        for suffix in ("csv", "pdf"):
            destination = tmp_path / f"report.{suffix}"
            monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args: (str(destination), ""))
            history.export_button.click()
            settle(reopened)
            assert destination.exists(), history.status.text()
            if suffix == "csv":
                with destination.open(newline="") as stream:
                    rows = list(csv.reader(stream))
                assert ["Comparison", "Total", "", "14", "9", "5"] in rows
                assert ["Removed file", "empty", "", "0", "0", "0"] in rows
            else:
                assert destination.read_bytes().startswith(b"%PDF-")
        history.selected.setCurrentIndex(1)
        assert history.comparison is None
        history.open_button.click()
        settle(reopened)
        assert reopened.dashboard.scans.result == first
        assert reopened.stack.currentWidget() is reopened.dashboard
        assert len(history.store.scans()) == 2
    finally:
        reopened.close()


def test_database_failure_keeps_scan(window, tmp_path):
    window.history.store.path = tmp_path  # Opening a directory as a database fails.
    window.dashboard.scans.start_scan(tmp_path)
    settle(window)
    assert window.dashboard.scans.result is not None
    assert "Saving scan history failed" in window.dashboard.scans.status.text()


def test_different_roots(tmp_path):
    folder = tmp_path / "other"
    folder.mkdir()
    with pytest.raises(ValueError, match="same folder"):
        compare(scan_directory(folder), scan_directory(tmp_path))


def test_history_selection_survives_navigation_and_unit_change(window, tmp_path):
    root = tmp_path / "data"
    root.mkdir()
    for n in range(3):
        (root / "data.bin").write_bytes(bytes(n))
        window.history.save(scan_directory(root))
        settle(window)
    history = window.history
    history.selected.setCurrentIndex(1)
    chosen = history.selected.currentData()
    history.compare_button.click()
    settle(window)
    comparison = history.comparison
    assert comparison is not None
    window.navigate("Settings")
    window.settings.units.setCurrentIndex(1)
    window.navigate("Scan History")
    settle(window)
    assert history.selected.currentData() == chosen
    assert history.comparison == comparison
    history.open_button.click()
    settle(window)
    from PySide6.QtWidgets import QLabel
    assert "Saved scan" in [w.text() for w in window.dashboard.scans.report.findChildren(QLabel)]
