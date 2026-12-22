import csv
from datetime import datetime
from io import StringIO

from PySide6.QtCore import QAbstractTableModel, QIODevice, QModelIndex, QSaveFile, Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QFileDialog, QHBoxLayout, QHeaderView,
    QLineEdit, QMessageBox, QSpinBox, QTableView, QVBoxLayout, QWidget,
)

from app.volume import format_size
from core.storage_analyzer import CATEGORY
from ui.widgets import button, label


def kind(entry):
    return "Folder" if entry.is_directory else CATEGORY.get(entry.extension, "Other")


class EntryTable(QAbstractTableModel):
    headers = ("Name", "Size", "Type", "Modified", "Location")

    def __init__(self, preferences, large):
        super().__init__()
        self.preferences = preferences
        self.large = large
        self.result = None
        self.rows = []
        self.column = 1
        self.descending = True

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.rows)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else (5 if self.large else 4)

    def headerData(self, section, orientation, role):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            return self.headers[section]

    def data(self, cell, role=Qt.DisplayRole):
        if not cell.isValid() or role not in (Qt.DisplayRole, Qt.ToolTipRole):
            return None
        index = self.rows[cell.row()]
        entry = self.result.entries[index]
        if role == Qt.ToolTipRole or cell.column() == 4:
            return str(self.result.root / self.result.relative_path(index))
        if cell.column() == 0:
            return entry.name
        if cell.column() == 1:
            return format_size(entry.size, self.preferences.binary)
        if cell.column() == 2:
            return kind(entry)
        return datetime.fromtimestamp(entry.modified_ns / 1e9).strftime("%Y-%m-%d %H:%M")

    def sort(self, column, order):
        if column < 0:
            return
        self.column = column
        self.descending = order == Qt.DescendingOrder
        self.replace(self.rows)

    def replace(self, rows):
        entries = self.result.entries if self.result else []
        keys = (lambda i: entries[i].name.casefold(), lambda i: entries[i].size,
                lambda i: kind(entries[i]), lambda i: entries[i].modified_ns,
                lambda i: str(self.result.relative_path(i)).casefold())
        self.beginResetModel()
        self.rows = sorted(rows, key=keys[self.column], reverse=self.descending)
        self.endResetModel()


class StoragePage(QWidget):
    def __init__(self, preferences, large=False):
        super().__init__()
        self.large = large
        self.folder = 0
        self.children = {}
        self.files = []
        self.model = EntryTable(preferences, large)
        layout = QVBoxLayout(self)
        self.path = label("Scan a folder on the Dashboard to get started.", "hint", True)
        layout.addWidget(self.path)
        controls = QHBoxLayout()
        layout.addLayout(controls)
        if large:
            controls.addWidget(label("Minimum size"))
            self.minimum = QSpinBox()
            self.minimum.setRange(0, 2147483647)
            self.minimum.setSuffix(" MiB")
            self.minimum.valueChanged.connect(self.refresh)
            controls.addWidget(self.minimum)
            controls.addStretch()
            self.open = button("Open folder", self.open_folder)
            self.export = button("Export CSV…", self.export_csv)
            controls.addWidget(self.open)
            controls.addWidget(self.export)
        else:
            self.up = button("Up", self.go_up)
            controls.addWidget(self.up)
            self.search = QLineEdit()
            self.search.setPlaceholderText("Search this folder")
            self.search.setClearButtonEnabled(True)
            self.search.textChanged.connect(self.refresh)
            controls.addWidget(self.search, 1)
            self.filter = QComboBox()
            self.filter.addItems(["All entries", "Files", "Folders"])
            self.filter.currentIndexChanged.connect(self.refresh)
            controls.addWidget(self.filter)
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.verticalHeader().hide()
        self.table.setSortingEnabled(True)
        self.table.sortByColumn(1, Qt.DescendingOrder)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.setColumnWidth(3, 146)
        self.table.activated.connect(self.activate)
        if large:
            self.table.selectionModel().selectionChanged.connect(self.update_actions)
        layout.addWidget(self.table, 1)
        self.count = label("", "hint")
        layout.addWidget(self.count)
        self.refresh()

    def set_scan(self, result, children, files):
        self.folder = 0
        self.model.result = result
        self.children = children
        self.files = files
        self.refresh()

    def refresh(self):
        result = self.model.result
        rows = []
        if result:
            entries = result.entries
            if self.large:
                limit = self.minimum.value() * 1024**2
                rows = (i for i in self.files if entries[i].size >= limit)
            else:
                query = self.search.text().casefold()
                mode = self.filter.currentIndex()
                rows = (i for i in self.children.get(self.folder, ())
                        if query in entries[i].name.casefold()
                        and (mode == 0 or entries[i].is_directory == (mode == 2)))
            self.path.setText(str(result.root / result.relative_path(self.folder)))
        self.model.replace(rows)
        self.count.setText(f"{len(self.model.rows):,} matching entries" if result else "")
        if self.large:
            self.update_actions()
        else:
            self.up.setEnabled(self.folder != 0)

    def refresh_units(self):
        last = self.model.rowCount() - 1
        if last >= 0:
            self.model.dataChanged.emit(self.model.index(0, 1), self.model.index(last, 1),
                                        [Qt.DisplayRole])

    def update_actions(self):
        self.open.setEnabled(bool(self.table.selectionModel().selectedRows()))
        self.export.setEnabled(bool(self.model.rows))

    def activate(self, cell):
        if not self.large:
            index = self.model.rows[cell.row()]
            if self.model.result.entries[index].is_directory:
                self.enter(index)

    def enter(self, index):
        self.folder = index
        self.search.clear()
        self.refresh()

    def go_up(self):
        self.enter(self.model.result.entries[self.folder].parent)

    def open_folder(self):
        cells = self.table.selectionModel().selectedRows()
        if cells:
            result = self.model.result
            path = (result.root / result.relative_path(self.model.rows[cells[0].row()])).parent
            if not path.is_dir() or not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
                QMessageBox.warning(self, "Open folder", f"Could not open {path}")

    def export_csv(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export large files", "large-files.csv",
                                              "CSV files (*.csv)")
        if not path:
            return
        result = self.model.result
        try:
            output = QSaveFile(path)
            if not output.open(QIODevice.WriteOnly):
                raise OSError(output.errorString())
            buffer = StringIO()
            writer = csv.writer(buffer)
            writer.writerow(["Path", "Size (bytes)", "Category"])
            for i in self.model.rows:
                entry = result.entries[i]
                writer.writerow([str(result.root / result.relative_path(i)), entry.size, kind(entry)])
                if buffer.tell() >= 65536:
                    self.flush_csv(output, buffer)
            self.flush_csv(output, buffer)
            if not output.commit():
                raise OSError(output.errorString())
        except OSError as error:
            QMessageBox.warning(self, "Export failed", str(error))

    @staticmethod
    def flush_csv(output, buffer):
        data = buffer.getvalue().encode("utf-8", errors="backslashreplace")
        if output.write(data) != len(data):
            raise OSError(output.errorString())
        buffer.seek(0)
        buffer.truncate()
