import csv
from time import monotonic

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QFileDialog

from core.treemap import rectangles


def test_rectangle_areas():
    weights = [0, 1, 9, 30, 60]
    tiles = rectangles(enumerate(weights), 800, 450)
    assert {tile[0] for tile in tiles} == {1, 2, 3, 4}
    for index, x, y, w, h in tiles:
        assert 0 <= x < x + w <= 800
        assert 0 <= y < y + h <= 450
        assert w * h / (800 * 450) == pytest.approx(weights[index] / 100)
        for other, a, b, c, d in tiles:
            if index != other:
                assert x + w <= a or a + c <= x or y + h <= b or b + d <= y
    assert rectangles([(1, 0)], 100, 50) == []


def test_browse_completed_scan(window, application, tmp_path, monkeypatch):
    root = tmp_path / "scan"
    folder = root / "Media"
    folder.mkdir(parents=True)
    (folder / "movie.mp4").write_bytes(bytes(1024**2))
    (root / "note.txt").write_bytes(b"abc")
    (root / "empty").touch()
    scans = window.dashboard.scans
    scans.start_scan(root)
    deadline = monotonic() + 5
    while scans.worker is not None and monotonic() < deadline:
        QTest.qWait(10)
    assert scans.result is not None

    window.navigate("Storage Explorer")
    explorer = window.pages["Storage Explorer"]
    model = explorer.model
    assert model.rowCount() == 3
    explorer.search.setText("NOTE")
    assert model.data(model.index(0, 0)) == "note.txt"
    explorer.search.clear()
    explorer.filter.setCurrentIndex(2)
    assert model.rowCount() == 1
    explorer.table.activated.emit(model.index(0, 0))
    explorer.filter.setCurrentIndex(0)
    assert model.data(model.index(0, 0)) == "movie.mp4"
    explorer.up.click()
    explorer.table.sortByColumn(1, Qt.AscendingOrder)
    assert model.data(model.index(0, 0)) == "empty"

    window.navigate("Treemap")
    application.processEvents()
    page = window.pages["Treemap"]
    def click_tile(name):
        rect = next(rect for i, rect in page.map.tiles if scans.result.entries[i].name == name)
        QTest.mouseClick(page.map, Qt.LeftButton, pos=rect.center().toPoint())
    click_tile("Media")
    assert page.path.text() == str(folder)
    click_tile("movie.mp4")
    assert "100.0%" in page.detail.text()
    page.up.click()
    assert page.path.text() == str(root)

    window.navigate("Large Files")
    large = window.pages["Large Files"]
    assert large.model.rowCount() == 3
    large.minimum.setValue(1)
    assert large.model.rowCount() == 1
    assert large.model.data(large.model.index(0, 4)) == str(folder / "movie.mp4")
    target = tmp_path / "files.csv"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args: (str(target), ""))
    large.export.click()
    with target.open(newline="") as exported:
        assert list(csv.reader(exported))[1:] == [[str(folder / "movie.mp4"), "1048576", "Video"]]


def test_changing_units_preserves_selected_file(window, tmp_path):
    from core.scanner import scan_directory

    (tmp_path / "movie.mp4").write_bytes(bytes(1024**2))
    window.show_scan(scan_directory(tmp_path))
    large = window.pages["Large Files"]
    large.table.selectRow(0)
    window.settings.units.setCurrentIndex(1)
    assert large.open.isEnabled()
    assert large.model.data(large.model.index(0, 1)) == "1.0 MB"
