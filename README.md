# GUI Resource Monitor

A desktop app that shows CPU, memory, disk, and network usage live, keeps a history of it, and exports graphs as JPEG or PDF files.

Python Project: Iacob David-Gabriel (3B4)

## Status

The project is in the planning stage. There is no app to run yet.

- [ ] Phase 1: resource data collection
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
| Code and document checks | Ruff, PyMarkdown |

## Development setup

The project is developed on Windows. In PowerShell, from the project folder:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install psutil PySide6-Essentials pyqtgraph pytest pytest-qt pytest-cov ruff pymarkdownlnt
```

Check the code and the documents:

```powershell
python -m ruff check .
python -m pymarkdown scan -r --respect-gitignore .
```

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
