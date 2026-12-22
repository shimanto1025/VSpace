import os
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path


_GROUPS = {
    "Documents": "pdf txt md doc docx xls xlsx ppt pptx odt ods csv rtf epub",
    "Images": "jpg jpeg png gif webp tiff tif svg bmp heic avif raw",
    "Video": "mp4 mov mkv avi webm m4v mpg mpeg",
    "Audio": "mp3 wav flac m4a aac ogg opus",
    "Archives": "zip gz bz2 xz zst tar rar 7z tgz",
    "Code": "py js ts jsx tsx java c cpp h hpp rs go sh rb css html sql",
    "Applications": "deb rpm appimage so exe dll apk flatpak",
}
CATEGORY = {"." + ext: group for group, extensions in _GROUPS.items()
            for ext in extensions.split()}


@dataclass(slots=True)
class Entry:
    name: str
    parent: int | None
    is_directory: bool
    modified_ns: int
    size: int = 0

    @property
    def extension(self) -> str:
        return "" if self.is_directory else os.path.splitext(self.name)[1].lower()


@dataclass(slots=True)
class CategoryTotal:
    count: int = 0
    size: int = 0


@dataclass(slots=True)
class ScanResult:
    root: Path
    entries: list[Entry]
    files: int = 0
    directories: int = 0
    skipped_links: int = 0
    skipped_other: int = 0
    repeated_dirs: int = 0
    errors: int = 0
    error_samples: list[str] = field(default_factory=list)
    categories: dict[str, CategoryTotal] = field(default_factory=dict)
    largest_files: list[int] = field(default_factory=list)
    largest_directories: list[int] = field(default_factory=list)
    completed: datetime | None = None

    @property
    def size(self) -> int:
        return self.entries[0].size

    def relative_path(self, index: int) -> Path:
        parts = []
        while index:
            entry = self.entries[index]
            parts.append(entry.name)
            index = entry.parent
        return Path(*reversed(parts))

    def record_error(self, parent: int, name: str, error: OSError):
        self.errors += 1
        if len(self.error_samples) < 5:
            path = self.relative_path(parent) / name
            self.error_samples.append(f"{path}: {error.strerror or str(error)}")
