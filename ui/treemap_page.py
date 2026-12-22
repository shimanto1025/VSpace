from html import escape

from PySide6.QtCore import QEvent, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QHBoxLayout, QToolTip, QVBoxLayout, QWidget

from app.volume import format_size
from core.treemap import rectangles
from ui.storage_views import kind
from ui.widgets import button, label

COLORS = {"Folder": "#306459", "Documents": "#385d87", "Images": "#795477",
          "Video": "#764b54", "Audio": "#595382", "Archives": "#775d38",
          "Code": "#336779", "Applications": "#626634", "Other": "#485867"}


class StorageMap(QWidget):
    activated = Signal(int)

    def __init__(self, preferences):
        super().__init__()
        self.preferences = preferences
        self.result = None
        self.items = []
        self.tiles = []
        self.total = 0
        self.selected = None
        self.setMinimumHeight(300)
        self.setAccessibleName("Storage treemap")

    def set_folder(self, result, indices):
        self.result = result
        self.selected = None
        self.items = [(i, result.entries[i].size) for i in indices]
        self.total = sum(size for _, size in self.items)
        self.rebuild()

    def rebuild(self):
        self.tiles = [(i, QRectF(x, y, w, h)) for i, x, y, w, h in
                      rectangles(self.items, self.width(), self.height())]
        self.update()

    def resizeEvent(self, event):
        self.rebuild()
        super().resizeEvent(event)

    def metrics(self, entry):
        return f"{format_size(entry.size, self.preferences.binary)} · {entry.size / self.total:.1%}"

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#172427"))
        if not self.tiles:
            painter.setPen(QColor("#afc6c3"))
            painter.drawText(self.rect(), Qt.AlignCenter,
                             "No positive-size entries in this folder." if self.result
                             else "Scan a folder on the Dashboard to view its map.")
        for i, rect in self.tiles:
            entry = self.result.entries[i]
            color = QColor(COLORS[kind(entry)])
            painter.fillRect(rect, color.lighter(135) if self.selected == i else color)
            if min(rect.width(), rect.height()) < 3:
                continue
            painter.setPen(QColor("#172427"))
            painter.drawRect(rect)
            if rect.width() >= 44 and rect.height() >= 22:
                inner = rect.adjusted(5, 2, -5, -2)
                metrics = painter.fontMetrics()
                name = metrics.elidedText(entry.name, Qt.ElideRight, int(inner.width()))
                painter.setPen(Qt.white)
                painter.drawText(inner, Qt.AlignTop | Qt.AlignLeft, name)
                info = self.metrics(entry)
                if (inner.height() >= 2 * metrics.height()
                        and inner.width() >= metrics.horizontalAdvance(info)):
                    painter.drawText(inner.translated(0, metrics.height()),
                                     Qt.AlignTop | Qt.AlignLeft, info)
        painter.end()

    def hit(self, pos):
        return next((i for i, rect in self.tiles if rect.contains(pos)), None)

    def mousePressEvent(self, event):
        index = self.hit(event.position())
        if event.button() == Qt.LeftButton and index is not None:
            self.selected = index
            self.update()
            self.activated.emit(index)

    def event(self, event):
        if event.type() == QEvent.ToolTip:
            index = self.hit(event.pos())
            if index is not None:
                entry = self.result.entries[index]
                QToolTip.showText(event.globalPos(),
                                  f"{escape(entry.name)}<br>{kind(entry)} · {self.metrics(entry)}", self)
            else:
                QToolTip.hideText()
            return True
        return super().event(event)


class TreemapPage(QWidget):
    def __init__(self, preferences):
        super().__init__()
        layout = QVBoxLayout(self)
        bar = QHBoxLayout()
        self.up = button("Up", self.go_up)
        self.up.setEnabled(False)
        bar.addWidget(self.up)
        self.path = label("", "hint", True)
        bar.addWidget(self.path, 1)
        layout.addLayout(bar)
        self.map = StorageMap(preferences)
        self.map.activated.connect(self.activate)
        layout.addWidget(self.map, 1)
        self.detail = label("", "hint", True)
        layout.addWidget(self.detail)

    def set_scan(self, result, children, files):
        self.result = result
        self.children = children
        self.enter(0)

    def enter(self, index):
        self.folder = index
        self.map.set_folder(self.result, self.children.get(index, ()))
        self.path.setText(str(self.result.root / self.result.relative_path(index)))
        self.up.setEnabled(index != 0)
        self.detail.setText("Click a folder to explore it or a file to see its size.")

    def activate(self, index):
        entry = self.result.entries[index]
        if entry.is_directory:
            self.enter(index)
        else:
            self.detail.setText(f"{entry.name} · {kind(entry)} · {self.map.metrics(entry)}")

    def refresh_units(self):
        if self.map.selected is not None:
            self.activate(self.map.selected)
        self.map.update()

    def go_up(self):
        self.enter(self.result.entries[self.folder].parent)
