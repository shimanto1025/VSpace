import pytest
from PySide6.QtCore import QSettings, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog, QPushButton

from app.settings import Preferences
from app.styles import STYLE
from app.volume import format_size, read_volume
from ui.main_window import MainWindow, PAGES, UPCOMING


@pytest.fixture(scope="session")
def application():
    app = QApplication.instance() or QApplication([])
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    yield app


@pytest.fixture
def window(application, tmp_path):
    store = QSettings(str(tmp_path / "settings.ini"), QSettings.Format.IniFormat)
    widget = MainWindow(Preferences(store))
    widget.show()
    application.processEvents()
    yield widget
    widget.close()


def test_navigation(window):
    assert window.isVisible()
    for name in PAGES:
        QTest.mouseClick(window.buttons[name], Qt.MouseButton.LeftButton)
        assert window.stack.currentWidget() is window.pages[name]
        assert window.buttons[name].isChecked()
        if name in UPCOMING:
            window.pages[name].findChild(QPushButton).click()
            assert window.stack.currentWidget() is window.dashboard


def test_refresh_and_preferences(window, tmp_path, monkeypatch):
    window.navigate("Settings")
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *args: str(tmp_path))
    window.settings.findChild(QPushButton).click()
    window.settings.units.setCurrentIndex(1)
    window.preferences.store.sync()
    restored = Preferences(QSettings(window.preferences.store.fileName(), QSettings.Format.IniFormat))
    assert restored.location == tmp_path
    assert restored.binary is False
    assert str(tmp_path) in window.dashboard.location.text()
    assert window.dashboard.gauge.fraction is not None
    assert window.dashboard.values[0].text() == format_size(read_volume(tmp_path).total, False)
    window.preferences.location = tmp_path / "missing"
    window.navigate("Dashboard")
    window.dashboard.refresh_button.click()
    assert window.dashboard.headline.text() == "Volume unavailable"
    assert all(value.text() == "—" for value in window.dashboard.values)


@pytest.mark.parametrize("size,binary,expected", [
    (0, True, "0 B"), (1024, True, "1.0 KiB"), (1024**3, True, "1.0 GiB"),
    (1000, False, "1.0 kB"), (1000**3, False, "1.0 GB"),
])
def test_format_size(size, binary, expected):
    assert format_size(size, binary) == expected
