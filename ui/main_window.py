from pathlib import Path

from PySide6.QtCore import QSize, Qt, QStandardPaths
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QButtonGroup, QHBoxLayout, QMainWindow, QPushButton, QScrollArea,
    QStackedWidget, QVBoxLayout, QWidget,
)

from app.database import HistoryStore
from ui.history import HistoryPage
from app.settings import Preferences
from ui.dashboard import Dashboard
from ui.settings_page import SettingsPage
from ui.storage_views import StoragePage
from ui.treemap_page import TreemapPage
from ui.widgets import icon, label

PAGES = {
    "Dashboard": "dashboard",
    "Storage Explorer": "folder",
    "Treemap": "map",
    "Large Files": "files",
    "Scan History": "history",
    "Settings": "settings",
}
LOGO = Path(__file__).resolve().parents[1] / "assets" / "vspace.svg"


class PageStack(QStackedWidget):
    """Let the scroll area follow the visible page's content height."""
    def sizeHint(self):
        page = self.currentWidget()
        return page.sizeHint() if page else super().sizeHint()

    def minimumSizeHint(self):
        page = self.currentWidget()
        return page.minimumSizeHint() if page else super().minimumSizeHint()


class MainWindow(QMainWindow):
    def __init__(self, preferences: Preferences | None = None, database_path: Path | None = None):
        super().__init__()
        self.setWindowTitle("VSpace — Dashboard")
        self.setWindowIcon(QIcon(str(LOGO)))
        self.resize(1080, 760)
        self.setMinimumSize(780, 540)
        self.preferences = preferences if preferences is not None else Preferences()
        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        shell = QHBoxLayout(root)
        shell.setSpacing(0)
        shell.setContentsMargins(0, 0, 0, 0)
        rail = QWidget()
        rail.setObjectName("rail")
        rail.setFixedWidth(204)
        sidebar = QVBoxLayout(rail)
        sidebar.setContentsMargins(16, 24, 16, 20)
        sidebar.setSpacing(5)
        brand = QHBoxLayout()
        brand.setSpacing(10)
        mark = label("")
        mark.setPixmap(self.windowIcon().pixmap(36, 36))
        brand.addWidget(mark)
        brand.addWidget(label("VSpace", "brand"))
        brand.addStretch()
        sidebar.addLayout(brand)
        sidebar.addSpacing(35)
        sidebar.addWidget(label("WORKSPACE", "section"))
        sidebar.addSpacing(6)
        self.buttons = {}
        self.nav_group = QButtonGroup(self)
        for title, symbol in PAGES.items():
            if title == "Settings":
                sidebar.addStretch()
            nav = QPushButton(icon(symbol), "  " + title)
            nav.setIconSize(QSize(18, 18))
            nav.setObjectName("nav")
            nav.setAccessibleName(title)
            nav.setCheckable(True)
            nav.setCursor(Qt.CursorShape.PointingHandCursor)
            nav.clicked.connect(lambda checked=False, name=title: self.navigate(name))
            self.nav_group.addButton(nav)
            self.buttons[title] = nav
            sidebar.addWidget(nav)
        shell.addWidget(rail)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        content = QWidget()
        content.setObjectName("content")
        body = QVBoxLayout(content)
        body.setContentsMargins(30, 22, 30, 24)
        body.setSpacing(10)
        self.crumb = label("", "crumb")
        body.addWidget(self.crumb)
        self.heading = label("", "pageTitle")
        body.addWidget(self.heading)
        body.addSpacing(4)
        self.stack = PageStack()
        self.stack.currentChanged.connect(self.stack.updateGeometry)
        body.addWidget(self.stack, 1)
        self.dashboard = Dashboard(self.preferences, self.navigate)
        self.settings = SettingsPage(self.preferences)
        self.settings.changed.connect(self.dashboard.refresh)
        self.settings.changed.connect(self.dashboard.scans.render_report)
        self.closing_after_scan = False
        self.dashboard.scans.idle.connect(self.finish_close)
        self.pages = {"Dashboard": self.dashboard, "Settings": self.settings}
        self.scan_pages = {
            "Storage Explorer": StoragePage(self.preferences),
            "Treemap": TreemapPage(self.preferences),
            "Large Files": StoragePage(self.preferences, large=True),
        }
        self.pages.update(self.scan_pages)
        self.dashboard.scans.completed.connect(self.show_scan)
        for page in self.scan_pages.values():
            self.settings.changed.connect(page.refresh_units)
        if database_path is None:
            data = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericDataLocation)
            database_path = Path(data) / "VSpace" / "history.sqlite3"
        self.history = HistoryPage(HistoryStore(database_path), self.preferences)
        self.pages["Scan History"] = self.history
        self.dashboard.scans.completed.connect(self.history.save)
        self.history.opened.connect(self.open_saved)
        self.history.save_failed.connect(self.dashboard.scans.status.setText)
        self.history.idle.connect(self.finish_close)
        self.settings.changed.connect(lambda: self.history.set_records(self.history.records))
        for page in self.pages.values():
            self.stack.addWidget(page)
        scroll.setWidget(content)
        self.scroll = scroll
        shell.addWidget(scroll, 1)
        self.navigate("Dashboard")

    def show_scan(self, result):
        children = {}
        files = []
        for index, entry in enumerate(result.entries):
            if entry.parent is not None:
                children.setdefault(entry.parent, []).append(index)
            if not entry.is_directory:
                files.append(index)
        for page in self.scan_pages.values():
            page.set_scan(result, children, files)

    def open_saved(self, result):
        panel = self.dashboard.scans
        panel.result = result
        panel.historical = True
        panel.render_report()
        if panel.worker is None:
            panel.status.setText("Viewing a saved scan.")
        self.show_scan(result)
        self.navigate("Dashboard")

    def navigate(self, title):
        if title == "Scan History":
            self.history.refresh()
        self.stack.setCurrentWidget(self.pages[title])
        self.buttons[title].setChecked(True)
        self.heading.setText("Storage overview" if title == "Dashboard" else title)
        self.crumb.setText(f"Workspace   /   {title}")
        self.scroll.verticalScrollBar().setValue(0)
        self.setWindowTitle(f"VSpace — {title}")

    def closeEvent(self, event):
        if self.dashboard.scans.worker is not None:
            self.closing_after_scan = True
            self.dashboard.scans.cancel_scan()
            event.ignore()
        elif self.history.worker is not None:
            self.closing_after_scan = True
            event.ignore()
        else:
            super().closeEvent(event)

    def finish_close(self):
        if self.closing_after_scan:
            self.close()
