import pytest
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication

from app.settings import Preferences
from app.styles import STYLE
from ui.main_window import MainWindow


@pytest.fixture(scope="session")
def application():
    app = QApplication.instance() or QApplication([])
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    yield app


@pytest.fixture
def window(application, tmp_path):
    store = QSettings(str(tmp_path / "settings.ini"), QSettings.Format.IniFormat)
    widget = MainWindow(Preferences(store), tmp_path / 'history.sqlite3')
    widget.show()
    application.processEvents()
    yield widget
    widget.close()
