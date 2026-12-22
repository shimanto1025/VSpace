from pathlib import Path

from PySide6.QtCore import QSettings


class Preferences:
    def __init__(self, store: QSettings | None = None):
        self.store = store if store is not None else QSettings("VSpace", "VSpace")

    @property
    def location(self) -> Path:
        return Path(self.store.value("volume/location", str(Path.home()), type=str))

    @location.setter
    def location(self, path: Path):
        self.store.setValue("volume/location", str(path))

    @property
    def binary(self) -> bool:
        return self.store.value("display/binary", True, type=bool)

    @binary.setter
    def binary(self, enabled: bool):
        self.store.setValue("display/binary", enabled)
