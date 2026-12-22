from pathlib import Path
from threading import Event

from PySide6.QtCore import QThread, Signal

from core.scanner import ScanCancelled, scan_directory


class ScanWorker(QThread):
    progress = Signal(object)

    def __init__(self, path: Path, parent):
        super().__init__(parent)
        self.path = path
        self.cancel = Event()
        self.result = None
        self.error = ""

    def run(self):
        try:
            self.result = scan_directory(self.path, self.cancel, self.progress.emit)
        except ScanCancelled:
            pass
        except OSError as error:
            self.error = f"{self.path}: {error.strerror or error}"
        except Exception as error:
            self.error = f"Scan could not finish: {error}"
