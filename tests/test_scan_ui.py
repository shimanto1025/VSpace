from threading import Event
from time import monotonic

from PySide6.QtCore import QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QFileDialog, QLabel

from core.scanner import Progress, ScanCancelled
from ui import scan_worker


def wait_for(predicate):
    deadline = monotonic() + 5
    while not predicate() and monotonic() < deadline:
        QTest.qWait(5)
    assert predicate()


def test_scan_from_dashboard(window, tmp_path, monkeypatch):
    folder = tmp_path / "Music"
    folder.mkdir()
    (folder / "song.mp3").write_bytes(b"x" * 2048)
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *args: str(folder))
    panel = window.dashboard.scans
    panel.choose.click()
    wait_for(lambda: panel.worker is None)
    assert panel.result.files == 1 and panel.result.size == 2048
    text = [w.text() for w in panel.report.findChildren(QLabel)]
    assert {"song.mp3", "Audio", "2.0 KiB"} <= set(text)
    window.navigate("Settings")
    window.settings.units.setCurrentIndex(1)
    assert "2.0 kB" in [w.text() for w in panel.report.findChildren(QLabel)]
    panel.start_scan(folder / "missing")
    wait_for(lambda: panel.worker is None)
    assert panel.status.text().startswith("Could not scan")
    assert panel.result.size == 2048


def test_cancel_keeps_result_and_gui_responsive(window, tmp_path, monkeypatch):
    folder = tmp_path / "sample"
    folder.mkdir()
    panel = window.dashboard.scans
    panel.start_scan(folder)
    wait_for(lambda: panel.worker is None)
    previous = panel.result
    began = Event()

    def cancellable_scan(path, cancel, progress):
        progress(Progress(str(path), 15, 2, 50))
        began.set()
        if cancel.wait(5):
            raise ScanCancelled
        raise RuntimeError("cancel was not received")

    monkeypatch.setattr(scan_worker, "scan_directory", cancellable_scan)
    panel.start_scan(folder)
    wait_for(lambda: began.is_set() and "15 files" in panel.status.text())
    worker = panel.worker
    panel.start_scan(folder)
    assert panel.worker is worker
    window.buttons["Settings"].click()
    assert window.stack.currentWidget() is window.settings
    window.buttons["Dashboard"].click()
    QTimer.singleShot(0, panel.cancel_button.click)
    wait_for(lambda: panel.worker is None)
    assert panel.result is previous and panel.choose.isVisible()
    assert "cancelled" in panel.status.text()

    panel.start_scan(folder)
    wait_for(lambda: "15 files" in panel.status.text())
    window.close()
    wait_for(lambda: panel.worker is None and not window.isVisible())
