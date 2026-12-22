import csv
import os
from html import escape
from pathlib import Path
from tempfile import NamedTemporaryFile

from PySide6.QtCore import QMarginsF
from PySide6.QtGui import QPdfWriter, QTextDocument


def report_rows(scan, baseline=None, changes=()):
    yield ("Section", "Name or path", "Count", "Bytes", "Previous bytes", "Change (bytes)")
    yield ("Scan", str(scan.root), "", "", "", "")
    yield ("Completed", scan.completed.isoformat(), "", "", "", "")
    yield ("Total", "Files", scan.files, scan.size, "", "")
    yield ("Total", "Subfolders", scan.directories, "", "", "")
    yield ("Coverage", "Read errors", scan.errors, "", "", "")
    for name, group in sorted(scan.categories.items()):
        yield ("Category", name, group.count, group.size, "", "")
    for label, indices in (("Largest file", scan.largest_files),
                           ("Largest folder", scan.largest_directories)):
        for i in indices:
            yield (label, str(scan.relative_path(i)), "", scan.entries[i].size, "", "")
    if baseline is not None:
        yield ("Baseline", baseline.completed.isoformat(), "", "", "", "")
        yield ("Baseline", "Read errors", baseline.errors, "", "", "")
        yield ("Comparison", "Total", "", scan.size, baseline.size, scan.size - baseline.size)
        for change in changes:
            yield (f"{change.status} {change.kind.lower()}", change.path, "",
                   change.after, change.before, change.delta)


def export_report(path: Path, scan, baseline=None, changes=()):
    rows = report_rows(scan, baseline, changes)
    with NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        temporary = Path(temp.name)
    try:
        if path.suffix.lower() == ".csv":
            with temporary.open("w", encoding="utf-8", errors="backslashreplace", newline="") as stream:
                csv.writer(stream).writerows(rows)
        elif path.suffix.lower() == ".pdf":
            # Bound the printed comparison to keep a summary readable on paper.
            rows = report_rows(scan, baseline, changes[:50])
            cells = "".join("<tr>" + "".join(f"<td>{escape(str(value))}</td>" for value in row)
                            + "</tr>" for row in rows)
            note = f"<p>Showing 50 of {len(changes)} changed entries.</p>" if len(changes) > 50 else ""
            writer = QPdfWriter(str(temporary))
            writer.setTitle("VSpace storage report")
            writer.setPageMargins(QMarginsF(12, 12, 12, 12))
            doc = QTextDocument()
            doc.setHtml(f"<h1>VSpace storage report</h1>{note}<table cellpadding='3'>{cells}</table>")
            doc.print_(writer)
            del writer
            if temporary.stat().st_size == 0:
                raise OSError("The PDF could not be written.")
        else:
            raise ValueError("Choose a .csv or .pdf filename.")
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
