# VSpace

VSpace is an offline Linux desktop application for finding what uses disk space and seeing what changed between scans. Scan a folder or mounted drive, explore its contents as a table or treemap, and compare saved snapshots. The scanner reads filesystem metadata and leaves scanned files in place.

![VSpace Dashboard](docs/images/dashboard.png)

## Requirements

- Linux with a graphical desktop for interactive use
- Python 3.11 or newer, with `venv` and `pip`
- Git if cloning the repository, or an archive extractor if using the ZIP

The project uses PySide6 Essentials for the interface, Python's SQLite module for history, and pytest for tests. Install dependencies once using a package index or compatible local wheels. Scanning, browsing, comparison and reporting then work offline.

## Get the source

```bash
git clone https://github.com/shimanto1025/VSpace
cd VSpace
```

**Or extract the release ZIP.** From the directory containing the download, run these commands in a fresh location.

```bash
unzip VSpace-Final.zip
cd VSpace
```

The project root contains `main.py`, `requirements.txt` and this README.

## Install and launch

```bash
python3 --version
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

For later launches, run `.venv/bin/python main.py` from the project root. On Debian or Ubuntu, install the matching `python3-venv` package if environment creation reports a missing ensurepip. If Qt reports a missing xcb-cursor runtime, install `libxcb-cursor0` and launch again from a graphical session.

For an offline installation, collect wheels on a connected machine with matching Linux architecture and Python version. Run `python3 -m pip download -r requirements.txt -d wheels`, transfer the wheel directory alongside the source, then run `.venv/bin/python -m pip install --no-index --find-links wheels -r requirements.txt`.

## First scan

1. Open **Dashboard → Scan folder…** and select a folder. For a whole drive, select its mount point. Counts update during traversal. **Cancel scan** keeps the previous completed result available.
2. Read the folder's logical size, file count, subfolder count and categories under **Last completed scan**. Check any read errors before interpreting the totals.
3. Open **Storage Explorer** to sort entries by a column, search the current folder by name or filter by entry type. Double-click a folder or activate it with Enter. **Up** returns to its parent.
4. Open **Treemap** for a proportional view of the current level. Hover for details, click a file for its size and share, or click a folder to drill down. Empty entries remain visible in Explorer.
5. In **Large Files**, set **Minimum size** in MiB, select a row to open its containing folder, or choose **Export CSV…** to save the filtered list in the current sort order.

![VSpace Treemap](docs/images/treemap.png)

## Compare scans and export a report

Completed scans are saved automatically. Scan the same folder again after its contents change. In **Scan History**, select the newer snapshot, choose an earlier scan of that folder, then click **Compare**. The net change comes from the two root totals. The table lists up to 100 changed paths by absolute size difference. Storage over time shows up to eight snapshots ending with the selected one.

Choose **Export report…** for a snapshot summary with categories and the largest files and folders. After a comparison the report also includes changes. CSV includes all changed entries in exact bytes. PDF includes up to 50 changes. Use **Open scan** to reopen a snapshot in Dashboard, Explorer, Treemap and Large Files, even if the original storage is disconnected. Opening a containing folder still requires the folder to exist on the computer.

## Understand the measurements

- The dashboard's live volume gauge shows the filesystem containing the location selected in **Settings**. The folder report below it is a snapshot. **Refresh usage** updates the gauge. **Scan folder…** takes a new snapshot.
- File sizes are logical byte lengths. Sparse files may occupy fewer disk blocks. Separate hard-linked names contribute separately. A folder includes all its descendants, so adding nested folder totals double-counts bytes.
- Hidden entries are included. Symbolic links and special files are skipped. Inaccessible or disappearing entries are counted as read errors. A rename or move can appear as a removal and an addition.
- Settings switch between binary and decimal display units. The Large Files threshold is always MiB. Scan history lives in `$XDG_DATA_HOME/VSpace/history.sqlite3`, normally `~/.local/share/VSpace/history.sqlite3`. Snapshots contain names, paths and metadata. Close VSpace before copying its database for backup.
- This release supports Linux. Very large scans use memory for the entry hierarchy, and comparing two snapshots loads both. History grows with each completed scan.

## Tests and project documentation

Run all tests from the project root.

```bash
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest -q
```

See the [testing guide](docs/TESTING.md) for setup, individual cases and troubleshooting. The [project report](docs/VSpace-Project-Report.pdf) describes the architecture, worked comparison, verification and five-stage handoff.

| Path | Contents |
| --- | --- |
| `main.py` | Desktop entry point |
| `app/` | Preferences, volume information, styles and SQLite store |
| `core/` | Scanner, entry model, treemap geometry, comparison and report writers |
| `ui/` | Desktop pages, controls and background workers |
| `tests/` | Automated unit and GUI integration tests |
| `assets/`, `docs/` | Application icon, screenshots, testing guide and project report |

## License

VSpace is open source under the [MIT License](LICENSE). Commercial use, modification and redistribution are permitted. See the [terms summary](TERMS.md) for the notice requirement and third-party licensing information.

## Author

KAZI SHIMANTO HAQUE