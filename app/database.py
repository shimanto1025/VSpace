import json
import os
import sqlite3
from contextlib import closing, contextmanager
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from core.storage_analyzer import CategoryTotal, Entry, ScanResult


@dataclass(frozen=True)
class SavedScan:
    id: int
    root: Path
    completed: datetime
    size: int
    files: int
    directories: int


class HistoryStore:
    def __init__(self, path: Path):
        self.path = path

    @contextmanager
    def connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS scans (
                id INTEGER PRIMARY KEY, root BLOB NOT NULL, completed TEXT NOT NULL,
                size INTEGER NOT NULL, files INTEGER NOT NULL, directories INTEGER NOT NULL,
                details TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS entries (
                scan INTEGER NOT NULL, position INTEGER NOT NULL, parent INTEGER,
                name BLOB NOT NULL, directory INTEGER NOT NULL, modified INTEGER NOT NULL,
                size INTEGER NOT NULL, PRIMARY KEY(scan, position)) WITHOUT ROWID""")
            yield db

    def save(self, scan: ScanResult):
        details = {key: getattr(scan, key) for key in (
            "skipped_links", "skipped_other", "repeated_dirs", "errors", "error_samples",
            "largest_files", "largest_directories")}
        details["categories"] = {name: [c.count, c.size] for name, c in scan.categories.items()}
        with self.connect() as db:
            cursor = db.execute("""INSERT INTO scans(root, completed, size, files, directories,
                                details) VALUES (?, ?, ?, ?, ?, ?)""",
                                (os.fsencode(scan.root), scan.completed.isoformat(), scan.size,
                                 scan.files, scan.directories, json.dumps(details)))
            scan_id = cursor.lastrowid
            db.executemany("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?)",
                           ((scan_id, i, e.parent, os.fsencode(e.name), e.is_directory,
                             e.modified_ns, e.size) for i, e in enumerate(scan.entries)))
        return scan_id

    def scans(self):
        with self.connect() as db:
            rows = db.execute("SELECT id, root, completed, size, files, directories "
                              "FROM scans ORDER BY julianday(completed) DESC, id DESC")
            return [SavedScan(i, Path(os.fsdecode(root)), datetime.fromisoformat(date),
                              size, files, dirs) for i, root, date, size, files, dirs in rows]

    def load(self, scan_id: int):
        with self.connect() as db:
            row = db.execute("SELECT root, completed, files, directories, details FROM scans "
                             "WHERE id=?", (scan_id,)).fetchone()
            if row is None:
                raise ValueError("The selected scan is unavailable.")
            root, completed, files, directories, details = row
            metadata = json.loads(details)
            metadata["categories"] = {k: CategoryTotal(*v) for k, v in metadata["categories"].items()}
            entries = [Entry(os.fsdecode(name), parent, bool(folder), modified, size)
                       for name, parent, folder, modified, size in db.execute(
                           "SELECT name, parent, directory, modified, size FROM entries "
                           "WHERE scan=? ORDER BY position", (scan_id,))]
            if not entries:
                raise ValueError("The saved scan has no root entry.")
            return ScanResult(Path(os.fsdecode(root)), entries, files, directories,
                              completed=datetime.fromisoformat(completed), **metadata)
