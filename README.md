# GUI Resource Monitor

A desktop app that shows CPU, memory, disk, and network usage live, keeps a history of it, and exports graphs as JPEG or PDF files.

Python Project: Iacob David-Gabriel (3B4)

## Status

The app shows the metrics live in a window and saves them in a database. Showing the history and exporting it follow in the next phases.

- [x] Phase 1: resource data collection
- [x] Phase 2: GUI design and real-time display
- [x] Phase 3: data storage and historical logging
- [ ] Phase 4: historical data visualization
- [ ] Phase 5: exporting graphs and reports
- [ ] Phase 6: testing, performance optimization, and refinement

## Technologies

| Purpose | Tool |
| --- | --- |
| Language | Python 3.14 (3.13 also supported) |
| System metrics | psutil |
| Interface | PySide6 |
| Graphs | Drawn with Qt; PyQtGraph for the history (from phase 4) |
| Storage | SQLite |
| Tests | pytest, pytest-qt, pytest-cov |
| Code and document checks | Ruff, Pyright, PyMarkdown |

## Install and run

The project is developed on Windows. In PowerShell, from the project folder:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m resource_monitor
```

The window shows the last five minutes of CPU, memory, disk, and network use, and the programs that use the most. The metrics are updated every second, and the programs every two seconds. Close the window to stop.

| Key | Action |
| --- | --- |
| P | Pause or resume |
| T | Switch between the dark and light theme |
| L | Turn the line that shows the values of one moment on or off |
| Left, Right | Move that line, as pointing at a graph does |
| Ctrl+Q | Quit |

The theme, the line setting, and the window's size are saved in a settings file of the user.

## Saved data

While the app runs, it saves every sample on this computer only. On Windows, the files are in `%LOCALAPPDATA%\Resource Monitor`:

| File | Content |
| --- | --- |
| `history.db` | Samples of the last 30 days, and a summary of each minute of the last year. With full tables, it needs about 380 MB. |
| `resource_monitor.log` | Errors |

SQLite also creates `history.db-wal` and `history.db-shm` while the database is in use. The names of programs are not saved.

If the window says that history is not being saved because the file is not a database, close the app and move `history.db` to another folder. The app creates a new one at the next start.

## Test and check

Install the development packages, then run the tests and the checks:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest --cov
python -m ruff check .
python -m pyright
python -m pymarkdown scan -r --respect-gitignore .
```

GitHub also runs the tests on Linux at every push, with Python 3.13 and 3.14, as set in [tests.yml](.github/workflows/tests.yml).

## Documents

| File | Content |
| --- | --- |
| [SPECIFICATIONS.md](SPECIFICATIONS.md) | Course requirements and rules |
| [ARCHITECTURE.md](ARCHITECTURE.md) | How the app will be built, phase by phase |
| [DESIGN.md](DESIGN.md) | How the interface looks and behaves |
| [DECISION_LOG.md](DECISION_LOG.md) | Major decisions and the reasons for them |
| [CODE_REVIEW_LOG.md](CODE_REVIEW_LOG.md) | Report of each code review |
| [PROMPT_LOG.md](PROMPT_LOG.md) | Prompts given to the AI assistant, and what was done |
| [SKILL_USAGE_LOG.md](SKILL_USAGE_LOG.md) | When the assistant's project skills were used |
| [SKILL_CHANGE_LOG.md](SKILL_CHANGE_LOG.md) | Changes to those skills |

## License

[MIT](LICENSE)
