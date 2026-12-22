from pathlib import Path

from PySide6.QtCore import Qt, Signal, Slot
from PySide6.QtWidgets import (
    QFileDialog, QGridLayout, QHBoxLayout, QProgressBar, QSizePolicy, QVBoxLayout, QWidget,
)

from app.settings import Preferences
from app.volume import format_size
from core.scanner import Progress
from core.storage_analyzer import ScanResult
from ui.scan_worker import ScanWorker
from ui.widgets import button, divider, label, panel


def path_label(text, width=60):
    short = text if len(text) <= width else "…" + text[-(width - 1):]
    widget = label(short, wrap=True)
    widget.setToolTip(text)
    widget.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
    return widget


class ScanPanel(QWidget):
    idle = Signal()
    completed = Signal(object)

    def __init__(self, preferences: Preferences):
        super().__init__()
        self.preferences = preferences
        self.historical = False
        self.result: ScanResult | None = None
        self.worker: ScanWorker | None = None
        self.layout_box = QVBoxLayout(self)
        self.layout_box.setContentsMargins(0, 0, 0, 0)
        self.layout_box.setSpacing(12)
        frame, box = panel()
        header = QHBoxLayout()
        header.addWidget(label("Directory analysis", "heading"), 1)
        self.choose = button("Scan folder…", self.choose_folder, "folder", "primary")
        self.cancel_button = button("Cancel scan", self.cancel_scan)
        header.addWidget(self.choose)
        header.addWidget(self.cancel_button)
        self.cancel_button.hide()
        box.addLayout(header)
        self.status = label("Choose a folder or mounted drive to measure its contents.", "hint", True)
        box.addWidget(self.status)
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setAccessibleName("Scan in progress")
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(5)
        self.progress.hide()
        box.addWidget(self.progress)
        self.layout_box.addWidget(frame)
        self.report = None

    def choose_folder(self):
        initial = self.result.root if self.result else self.preferences.location
        selected = QFileDialog.getExistingDirectory(self, "Select folder or mounted drive", str(initial))
        if selected:
            self.start_scan(Path(selected))

    def start_scan(self, path: Path):
        if self.worker is not None:
            return
        self.status.setText(f"Scanning {path}…")
        self.choose.hide()
        self.cancel_button.setEnabled(True)
        self.cancel_button.show()
        self.progress.show()
        self.worker = ScanWorker(path, self)
        self.worker.progress.connect(self.show_progress)
        self.worker.finished.connect(self.finish_scan)
        self.worker.start()

    @Slot(object)
    def show_progress(self, update: Progress):
        if self.worker is None or self.worker.cancel.is_set():
            return
        size = format_size(update.size, self.preferences.binary)
        self.status.setText(f"{update.files:,} files  ·  {update.directories:,} folders  ·  {size}"
                            f"\n{update.directory}")

    def cancel_scan(self):
        if self.worker is not None:
            self.worker.cancel.set()
            self.cancel_button.setEnabled(False)
            self.status.setText("Cancelling scan…")

    @Slot()
    def finish_scan(self):
        worker = self.worker
        self.worker = None
        self.progress.hide()
        self.cancel_button.hide()
        self.choose.show()
        if worker.cancel.is_set():
            self.status.setText(f"Scan cancelled: {worker.path}")
        elif worker.error:
            self.status.setText(f"Could not scan {worker.error}")
        else:
            self.historical = False
            self.result = worker.result
            self.status.setText("Scan complete with read errors." if self.result.errors else "Scan complete.")
            self.render_report()
            self.completed.emit(self.result)
        worker.deleteLater()
        self.idle.emit()

    def render_report(self):
        result = self.result
        if result is None:
            return
        if self.report is not None:
            self.layout_box.removeWidget(self.report)
            self.report.hide()
            self.report.deleteLater()
        frame, box = panel()
        self.report = frame
        self.layout_box.addWidget(frame)
        binary = self.preferences.binary
        box.addWidget(label("Saved scan" if self.historical else "Last completed scan", "heading"))
        box.addWidget(path_label(str(result.root), 90))
        box.addWidget(label(result.completed.strftime("%d %b %Y  ·  %H:%M:%S %Z"), "hint"))
        box.addSpacing(4)
        metrics = QGridLayout()
        for col, (title, value) in enumerate([
            ("Logical size", format_size(result.size, binary)),
            ("Files", f"{result.files:,}"), ("Subfolders", f"{result.directories:,}"),
        ]):
            metrics.setColumnStretch(col, 1)
            metrics.addWidget(label(title, "hint"), 0, col)
            metrics.addWidget(label(value, "metric"), 1, col)
        box.addLayout(metrics)
        if result.errors or result.skipped_links or result.skipped_other or result.repeated_dirs:
            counts = [(result.errors, "read errors"), (result.skipped_links, "links skipped"),
                      (result.skipped_other, "special entries skipped"),
                      (result.repeated_dirs, "repeated folders skipped")]
            box.addWidget(label("  ·  ".join(f"{n:,} {name}" for n, name in counts if n), "hint", True))
            if result.errors:
                box.addWidget(label("\n".join(result.error_samples), "hint", True))
        box.addWidget(divider())
        box.addWidget(label("File categories", "heading"))
        if not result.files:
            box.addWidget(label("No regular files found.", "hint"))
        categories = QGridLayout()
        categories.setColumnStretch(1, 1)
        for row, (name, group) in enumerate(sorted(result.categories.items(),
                                                   key=lambda pair: (-pair[1].size, pair[0]))):
            share = group.size / result.size if result.size else 0.0
            categories.addWidget(label(name), row, 0)
            bar = QProgressBar()
            bar.setRange(0, 1000)
            bar.setValue(round(share * 1000))
            bar.setTextVisible(False)
            bar.setAccessibleName(f"{name}: {share:.1%}")
            bar.setFixedHeight(7)
            categories.addWidget(bar, row, 1)
            categories.addWidget(label(f"{group.count:,} files", "hint"), row, 2)
            categories.addWidget(label(f"{format_size(group.size, binary)}  ·  {share:.1%}"), row, 3,
                                 Qt.AlignmentFlag.AlignRight)
        box.addLayout(categories)
        for title, indices in [("Largest files", result.largest_files),
                               ("Largest subfolders", result.largest_directories)]:
            if not indices:
                continue
            box.addWidget(divider())
            box.addWidget(label(title, "heading"))
            for index in indices:
                row = QHBoxLayout()
                path = str(result.relative_path(index))
                row.addWidget(path_label(path), 1)
                row.addWidget(label(format_size(result.entries[index].size, binary), "mint"))
                box.addLayout(row)
