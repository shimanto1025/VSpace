from collections import deque
from pathlib import Path

from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import (
    QComboBox, QFileDialog, QHBoxLayout, QHeaderView, QProgressBar,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from app.volume import format_size
from core.comparison import compare
from core.report_generator import export_report
from ui.widgets import button, label, panel


class HistoryJob(QThread):
    def __init__(self, operation, parent):
        super().__init__(parent)
        self.operation = operation
        self.value = None
        self.error = ""

    def run(self):
        try:
            self.value = self.operation()
        except Exception as exc:
            self.error = str(exc) or type(exc).__name__


class HistoryPage(QWidget):
    opened = Signal(object)
    save_failed = Signal(str)
    idle = Signal()

    def __init__(self, store, preferences):
        super().__init__()
        self.store = store
        self.preferences = preferences
        self.queue = deque()
        self.worker = None
        self.records = []
        self.comparison = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        frame, box = panel()
        layout.addWidget(frame)
        self.controls = frame
        box.addWidget(label("Saved scans", "heading"))
        self.selected = QComboBox()
        self.selected.setAccessibleName("Saved scan")
        box.addWidget(self.selected)
        self.details = label("", "hint", True)
        box.addWidget(self.details)
        actions = QHBoxLayout()
        self.open_button = button("Open scan", self.open_scan, "folder")
        self.export_button = button("Export report…", self.export)
        for control in (self.open_button, self.export_button, button("Refresh", self.refresh, "refresh")):
            actions.addWidget(control)
        box.addLayout(actions)
        box.addWidget(label("Compare with an earlier scan", "heading"))
        selection = QHBoxLayout()
        self.baseline = QComboBox()
        self.baseline.setAccessibleName("Earlier scan of the selected folder")
        selection.addWidget(self.baseline, 1)
        self.compare_button = button("Compare", self.compare_scans)
        selection.addWidget(self.compare_button)
        box.addLayout(selection)
        self.summary = label("", "hint", True)
        box.addWidget(self.summary)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Relative path", "Change", "Before", "After", "Difference"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        box.addWidget(self.table)
        self.trend_frame, self.trend = panel()
        layout.addWidget(self.trend_frame)
        self.status = label("", "hint", True)
        layout.addWidget(self.status)
        layout.addStretch()
        self.selected.currentIndexChanged.connect(self.update_selection)
        self.baseline.currentIndexChanged.connect(self.clear_comparison)
        self.update_selection()

    def submit(self, title, operation, callback, saving=False):
        self.queue.append((title, operation, callback, saving))
        if self.worker is None:
            self.run_next()

    def run_next(self):
        title, operation, callback, saving = self.queue.popleft()
        self.controls.setEnabled(False)
        self.status.setText(title + "…")
        job = HistoryJob(operation, self)
        self.worker = job

        def finish():
            if job.error:
                message = f"{title} failed: {job.error}"
                self.status.setText(message)
                if saving:
                    self.save_failed.emit(message)
            else:
                self.status.clear()
                callback(job.value)
            self.worker = None
            job.deleteLater()
            if self.queue:
                self.run_next()
            else:
                self.controls.setEnabled(True)
                self.idle.emit()

        job.finished.connect(finish)
        job.start()

    def save(self, scan):
        def persist():
            self.store.save(scan)
            return self.store.scans()
        self.submit("Saving scan history", persist,
                    lambda records: self.set_records(records, newest=True), saving=True)

    def refresh(self):
        self.submit("Reading scan history", self.store.scans, self.set_records)

    @staticmethod
    def caption(record):
        return f"#{record.id}   {record.completed:%Y-%m-%d %H:%M:%S %Z}   {record.root}"

    def set_records(self, records, newest=False):
        selected_id = self.selected.currentData()
        earlier_id = self.baseline.currentData()
        previous = self.comparison
        self.records = records
        self.selected.blockSignals(True)
        self.selected.clear()
        for record in records:
            self.selected.addItem(self.caption(record), record.id)
        index = self.selected.findData(selected_id)
        if not newest and index >= 0:
            self.selected.setCurrentIndex(index)
        self.selected.blockSignals(False)
        self.update_selection()
        if not newest and self.selected.currentData() == selected_id:
            index = self.baseline.findData(earlier_id)
            if index >= 0:
                self.baseline.setCurrentIndex(index)
                if previous is not None:
                    self.show_comparison(previous)

    def clear_comparison(self):
        self.comparison = None
        self.table.hide()
        self.table.setRowCount(0)
        self.summary.setText("Choose an earlier scan of this folder." if self.baseline.count()
                             else "A second scan of the same folder enables comparison.")

    def update_selection(self):
        index = self.selected.currentIndex()
        self.open_button.setEnabled(index >= 0)
        self.export_button.setEnabled(index >= 0)
        self.baseline.clear()
        while self.trend.count():
            widget = self.trend.takeAt(0).widget()
            widget.hide()
            widget.deleteLater()
        self.trend_frame.setVisible(index >= 0)
        if index < 0:
            self.details.setText("Scan a folder on the Dashboard to save its first snapshot.")
        else:
            selected = self.records[index]
            size = format_size(selected.size, self.preferences.binary)
            self.details.setText(f"{selected.root}\n{size}  ·  {selected.files:,} files  ·  "
                                 f"{selected.directories:,} subfolders")
            earlier = [r for r in self.records[index + 1:] if r.root == selected.root]
            for record in earlier:
                self.baseline.addItem(self.caption(record), record.id)
            series = [selected, *earlier[:7]]
            peak = max(r.size for r in series) or 1
            self.trend.addWidget(label("Storage over time", "heading"))
            for record in reversed(series):
                bar = QProgressBar()
                bar.setRange(0, 1000)
                bar.setValue(round(1000 * record.size / peak))
                caption = (f"#{record.id}   {record.completed:%d %b %H:%M}    "
                           + format_size(record.size, self.preferences.binary))
                bar.setAccessibleName(caption)
                bar.setTextVisible(False)
                bar.setFixedHeight(7)
                self.trend.addWidget(label(caption, "hint"))
                self.trend.addWidget(bar)
        self.compare_button.setEnabled(bool(self.baseline.count()))
        self.clear_comparison()

    def open_scan(self):
        scan_id = self.records[self.selected.currentIndex()].id
        self.submit("Opening saved scan", lambda: self.store.load(scan_id), self.opened.emit)

    def compare_scans(self):
        earlier = self.baseline.currentData()
        later = self.records[self.selected.currentIndex()].id

        def calculate():
            before, after = self.store.load(earlier), self.store.load(later)
            return before, after, compare(before, after)
        self.submit("Comparing scans", calculate, self.show_comparison)

    def show_comparison(self, result):
        self.comparison = result
        before, after, changes = result
        delta = after.size - before.size
        note = " Read errors may affect these changes." if before.errors or after.errors else ""
        self.summary.setText(f"Net change {delta:+,} bytes  ·  {len(changes):,} changed entries. "
                             f"Showing {min(100, len(changes)):,}, largest differences first.{note}")
        self.table.setRowCount(min(100, len(changes)))
        for row, c in enumerate(changes[:100]):
            for col, value in enumerate((c.path, f"{c.status} {c.kind.lower()}",
                                         f"{c.before:,}", f"{c.after:,}", f"{c.delta:+,}")):
                item = QTableWidgetItem(value)
                item.setToolTip(value)
                self.table.setItem(row, col, item)
        self.table.show()

    def export(self):
        scan_id = self.records[self.selected.currentIndex()].id
        filename, choice = QFileDialog.getSaveFileName(
            self, "Export storage report", f"vspace-scan-{scan_id}", "CSV (*.csv);;PDF (*.pdf)")
        if not filename:
            return
        path = Path(filename)
        if not path.suffix:
            path = path.with_suffix(".pdf" if "PDF" in choice else ".csv")
        comparison = self.comparison

        def write():
            if comparison is None:
                export_report(path, self.store.load(scan_id))
            else:
                before, after, changes = comparison
                export_report(path, after, before, changes)
        self.submit("Exporting report", write, lambda _: self.status.setText(f"Saved {path}"))
