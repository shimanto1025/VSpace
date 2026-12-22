# Running the VSpace test suite

## Set up once

Use a regular Linux user account and Python 3.11 or newer. Open a terminal in the project root containing `main.py` and `tests/`. A graphical session is optional for automated tests. The commands below use the virtual environment directly.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

If you already installed VSpace, reuse its virtual environment. See the README for offline wheel installation.

## Run every case

```bash
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest -q
```

The release suite collects **23 cases**. A clean run as a regular Linux user ends with **23 passed** and exit status 0. Execution time varies. The real permission-denied case skips when run as root because root can bypass permission bits.

For the commands below, set the Qt backend once in your test terminal.

```bash
export QT_QPA_PLATFORM=offscreen
.venv/bin/python -m pytest --collect-only -q    # List case identifiers
.venv/bin/python -m pytest -v                  # Print each result
.venv/bin/python -m pytest -x -vv              # Stop at the first failure
.venv/bin/python -m pytest --lf                # Rerun previous failures
```

## Select one area or case

| Test module | Cases | What it checks |
| --- | ---: | --- |
| `tests/test_foundation.py` | 7 | Navigation, settings persistence, volume errors and five size-format cases |
| `tests/test_scanner.py` | 6 | Metadata, totals, top five, links and special files, missing entries, permissions and cancellation |
| `tests/test_scan_ui.py` | 2 | Dashboard scan, unit refresh, failed scan, responsiveness, cancel and close |
| `tests/test_storage_views.py` | 3 | Tile geometry, explorer/treemap navigation, filter/export and selected-file retention |
| `tests/test_history.py` | 5 | Snapshot round trip, transaction rollback, reopen/compare/export, database failure, root matching and comparison retention |

```bash
.venv/bin/python -m pytest -v tests/test_history.py
.venv/bin/python -m pytest -v tests/test_history.py::test_history_workflow
.venv/bin/python -m pytest -v -k 'permission or cancel'
```

Pytest creates temporary directory trees, settings and test history databases. GUI integration tests drive Qt controls and wait for background work. Export tests write to temporary destinations. They can run without opening a native file picker.

## Manual desktop check

1. In a graphical terminal, run `unset QT_QPA_PLATFORM` if you set it above. Start `.venv/bin/python main.py`.
2. Make a disposable directory with one small text file in a subfolder. Scan the directory and check the file count and byte size. Open the subfolder in Explorer and Treemap.
3. Enlarge the text file, scan the same root again and open Scan History. Compare with the first snapshot. Both the file and its enclosing subfolder should grow. The net byte difference should equal the file's growth.
4. Export CSV and PDF. Open the outputs and check the root, snapshot time, total and comparison. Open Large Files, select a row and confirm **Open folder** launches your desktop file manager.
5. Close and relaunch VSpace. Open the earlier snapshot and confirm it shows the original size. Change storage units and navigate between history and settings. The selected comparison should survive navigation when it is active.

## Diagnose an unexpected result

- **Qt cannot connect to a display.** Set `QT_QPA_PLATFORM=offscreen` on the pytest command. Use a graphical desktop for manual checks.
- **Missing PySide6 or pytest.** Use the same `.venv/bin/python` for installation and execution.
- **No tests collected.** Run from the directory containing `tests/`; use `--collect-only -q` to inspect discovery.
- **A test fails.** Record the failing case identifier and traceback, then rerun that case with `-vv`. Record `.venv/bin/python --version` and `.venv/bin/python -m pip show PySide6-Essentials pytest` when sharing results.
