from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QComboBox, QFileDialog, QHBoxLayout, QVBoxLayout, QWidget

from app.settings import Preferences
from ui.widgets import button, divider, label, panel


class SettingsPage(QWidget):
    changed = Signal()

    def __init__(self, preferences: Preferences):
        super().__init__()
        self.preferences = preferences
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        frame, box = panel()
        box.addWidget(label("Dashboard preferences", "heading"))
        box.addSpacing(8)
        box.addWidget(label("Volume location"))
        box.addWidget(label("Show disk usage for the volume containing this folder.", "hint", True))
        row = QHBoxLayout()
        self.path = label(str(preferences.location), "mint", True)
        row.addWidget(self.path, 1)
        row.addWidget(button("Choose folder…", self.choose_folder, "folder"))
        box.addLayout(row)
        box.addSpacing(8)
        box.addWidget(divider())
        box.addSpacing(8)
        box.addWidget(label("Storage units"))
        self.units = QComboBox()
        self.units.setAccessibleName("Storage units")
        self.units.addItems(["Binary units (KiB, MiB, GiB)", "Decimal units (kB, MB, GB)"])
        self.units.setCurrentIndex(0 if preferences.binary else 1)
        self.units.currentIndexChanged.connect(self.set_units)
        box.addWidget(self.units)
        layout.addWidget(frame)
        layout.addStretch()

    def choose_folder(self):
        selected = QFileDialog.getExistingDirectory(self, "Choose a volume location", self.path.text())
        if selected:
            self.preferences.location = Path(selected)
            self.path.setText(selected)
            self.changed.emit()

    def set_units(self, index):
        self.preferences.binary = index == 0
        self.changed.emit()
