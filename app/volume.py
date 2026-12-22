from dataclasses import dataclass
from pathlib import Path
from shutil import disk_usage


@dataclass(frozen=True)
class Volume:
    location: Path
    total: int
    used: int
    free: int


def read_volume(location: Path) -> Volume:
    usage = disk_usage(location)
    return Volume(location, usage.total, usage.used, usage.free)


def format_size(size: int, binary: bool) -> str:
    units = ("B", "KiB", "MiB", "GiB", "TiB", "PiB") if binary else (
        "B", "kB", "MB", "GB", "TB", "PB"
    )
    divisor = 1024 if binary else 1000
    value = float(size)
    for unit in units[:-1]:
        if value < divisor:
            return f"{value:,.0f} {unit}" if unit == "B" else f"{value:,.1f} {unit}"
        value /= divisor
    return f"{value:,.1f} {units[-1]}"
