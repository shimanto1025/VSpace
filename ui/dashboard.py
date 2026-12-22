from math import cos, radians, sin

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from app.settings import Preferences
from app.volume import format_size, read_volume
from ui.widgets import button, divider, label, panel


class UsageGauge(QWidget):
    def __init__(self):
        super().__init__()
        self.fraction = None
        self.setFixedSize(166, 150)
        self.setAccessibleName("Volume utilization")

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        center = QPointF(self.width() / 2, self.height() / 2 + 3)
        for index in range(61):
            angle = radians(138 + index * 4.4)
            filled = self.fraction is not None and (index + 0.5) / 61 <= self.fraction
            pen = QPen(QColor("#9ae6c8" if filled else "#38524e"), 3)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            unit = QPointF(cos(angle), sin(angle))
            painter.drawLine(center + unit * 55, center + unit * 66)
        painter.setPen(QColor("#e9f5f0"))
        font = QFont(self.font())
        font.setPixelSize(27)
        font.setBold(True)
        painter.setFont(font)
        value = "—" if self.fraction is None else f"{self.fraction:.0%}"
        painter.drawText(QRectF(0, 51, self.width(), 38), Qt.AlignmentFlag.AlignCenter, value)
        font.setPixelSize(12)
        font.setBold(False)
        painter.setFont(font)
        painter.setPen(QColor("#b5c9c4"))
        painter.drawText(QRectF(0, 88, self.width(), 20), Qt.AlignmentFlag.AlignCenter, "used")


class Dashboard(QWidget):
    def __init__(self, preferences: Preferences, navigate):
        super().__init__()
        self.preferences = preferences
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)
        hero, hero_layout = panel("hero")
        row = QHBoxLayout()
        info = QVBoxLayout()
        info.setSpacing(8)
        info.addStretch()
        info.addWidget(label("VOLUME UTILIZATION", "section"))
        self.headline = label("", "metric", True)
        info.addWidget(self.headline)
        self.location = label("", "hint", True)
        info.addWidget(self.location)
        info.addStretch()
        row.addLayout(info, 1)
        self.gauge = UsageGauge()
        row.addWidget(self.gauge)
        hero_layout.addLayout(row)
        layout.addWidget(hero)

        cards = QHBoxLayout()
        cards.setSpacing(12)
        self.values = []
        for title, color in [("Capacity", "#b1c4cd"), ("Used space", "#a5e8cd"),
                             ("Available", "#97c5f0")]:
            frame, box = panel()
            name = label(title, "hint")
            value = label("—", "metric")
            value.setStyleSheet(f"color: {color}")
            self.values.append(value)
            box.addWidget(name)
            box.addWidget(value)
            cards.addWidget(frame, 1)
        layout.addLayout(cards)
        frame, box = panel()
        box.addWidget(label("Directory analysis", "heading"))
        box.addWidget(label("Directory scanning arrives in Stage 2.", "hint"))
        box.addSpacing(5)
        box.addWidget(divider())
        for title, value in [("Scanned files", "—"), ("Scanned directories", "—"),
                             ("Most recent scan", "No scans yet")]:
            line = QHBoxLayout()
            line.addWidget(label(title))
            line.addStretch()
            line.addWidget(label(value, "hint"))
            box.addLayout(line)
        layout.addWidget(frame)
        actions = QHBoxLayout()
        actions.addWidget(button("Volume settings", lambda: navigate("Settings"), "settings"))
        actions.addStretch()
        self.refresh_button = button("Refresh usage", self.refresh, "refresh", "link")
        actions.addWidget(self.refresh_button)
        layout.addLayout(actions)
        layout.addStretch()
        self.refresh()

    def refresh(self):
        path = self.preferences.location
        self.location.setText(f"Volume containing {path}")
        try:
            volume = read_volume(path)
        except (OSError, ValueError) as error:
            self.gauge.fraction = None
            self.headline.setText("Volume unavailable")
            self.location.setText(f"{path} • {error}")
            for value in self.values:
                value.setText("—")
        else:
            for value, size in zip(self.values, (volume.total, volume.used, volume.free)):
                value.setText(format_size(size, self.preferences.binary))
            self.gauge.fraction = volume.used / volume.total if volume.total else None
            self.headline.setText(f"{self.values[2].text()} available")
        self.gauge.update()
