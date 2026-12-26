# GUI Resource Monitor

A desktop app that shows CPU, memory, disk, and network usage live, keeps a history of it, and exports graphs as JPEG or PDF files.

Python Project: Iacob David-Gabriel (3B4)

## Status

The app collects the metrics and prints them in the terminal. The window with graphs follows in phase 2.

- [x] Phase 1: resource data collection
- [ ] Phase 2: GUI design and real-time display
- [ ] Phase 3: data storage and historical logging
- [ ] Phase 4: historical data visualization
- [ ] Phase 5: exporting graphs and reports
- [ ] Phase 6: testing, performance optimization, and refinement

## Technologies

| Purpose | Tool |
| --- | --- |
| Language | Python 3.14 (3.13 also supported) |
| System metrics | psutil |
| Interface | PySide6 |
| Graphs | PyQtGraph |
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

The app prints the metrics every second and the top programs every two seconds. Press Ctrl+C to stop it. The most recent five minutes of samples are kept in memory, and nothing is saved to disk yet.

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
| [DECISION_LOG.md](DECISION_LOG.md) | Major decisions and the reasons for them |
| [CODE_REVIEW_LOG.md](CODE_REVIEW_LOG.md) | Report of each code review |
| [PROMPT_LOG.md](PROMPT_LOG.md) | Prompts given to the AI assistant, and what was done |
| [SKILL_USAGE_LOG.md](SKILL_USAGE_LOG.md) | When the assistant's project skills were used |
| [SKILL_CHANGE_LOG.md](SKILL_CHANGE_LOG.md) | Changes to those skills |

## License

[MIT](LICENSE)
