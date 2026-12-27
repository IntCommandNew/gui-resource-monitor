# GUI Resource Monitor

A desktop app that shows CPU, memory, disk, and network usage live, keeps a history of it, and exports graphs as JPEG or PDF files.

Python Project: Iacob David-Gabriel (3B4)

## Status

The app shows the metrics live in a window, saves them in a database, shows the past year in graphs that can be zoomed, and exports these graphs. All phases are built.

- [x] Phase 1: resource data collection
- [x] Phase 2: GUI design and real-time display
- [x] Phase 3: data storage and historical logging
- [x] Phase 4: historical data visualization
- [x] Phase 5: exporting graphs and reports
- [x] Phase 6: testing, performance optimization, and refinement

## Technologies

| Purpose | Tool |
| --- | --- |
| Language | Python 3.14 (3.13 also supported) |
| System metrics | psutil |
| Interface | PySide6 |
| Graphs | Drawn with Qt (live) and PyQtGraph (history and export) |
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

The Live page shows the last five minutes of CPU, memory, disk, and network use, and the programs that use the most. The metrics are updated every second, and the programs every two seconds. Close the window to stop.

The History page shows the same metrics in any interval of the last year, with their average, lowest, and highest values. The statistics of the disk include its used space. In long intervals, a line shows averages, and the paler area behind it reaches from the lowest to the highest values. In intervals of up to about 17 minutes, the line goes through every sample. The page says which of the two it shows. Turn the mouse wheel over a graph to zoom, and drag it to scroll. The page does not move on by itself: choose the interval again to see the newest samples.

The Export button saves the open page as a PDF or JPEG file with one A4 page. For the Live page, it contains everything that the page shows, also the names of the top programs, so think of this before you share it. For the History page, it contains the visible interval, with a legend and statistics for each graph, and without the hidden metrics. In a PDF file, the graphs stay sharp at every size, and the text can be selected.

These keys work on both pages:

| Key | Action |
| --- | --- |
| V, H | Open the Live or the History page |
| Ctrl+Tab | Open the other page |
| P | Pause or resume (only Live) |
| T | Switch between the dark and light theme |
| L | Turn the line that shows the values of one moment on or off |
| Left, Right | Move that line, as pointing at a graph does |
| E | Export the graphs of the open page |
| Tab, then Enter or Space | Select a button, and click it |
| Ctrl+Q | Quit |

These work on the History page:

| Key | Action |
| --- | --- |
| F1 to F5 | Show the last hour, day, week, month, or year |
| F6 | Enter an own interval |
| Page Up, Page Down | Move to earlier or later times |
| +, - | Zoom in or out |
| 0 | Return to the chosen interval |
| C, M, D, N | Show or hide CPU, memory, disk, or network |

The theme, the line setting, the window's size, and the folder of the last export are saved in a settings file. On Windows, this is `%APPDATA%\Resource Monitor\window.ini`.

## Saved data

While the app runs, it saves every sample on this computer only. On Windows, the files are in `%LOCALAPPDATA%\Resource Monitor`:

| File | Content |
| --- | --- |
| `history.db` | Samples of the last 30 days, and a summary of each minute and each hour of the last year. With full tables, it needs about 390 MB. |
| `resource_monitor.log` | Errors |

A database from an earlier version of the app is completed at the next start. With a full year of data, this takes a few seconds.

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

## AI usage

This project was built with Claude Code, an AI coding assistant from Anthropic, using the model Claude Opus 5.6.

- **The assistant** wrote the code, the tests, and the documents, and reviewed the code after each phase.
- **The author** set the goals and the rules for the work, chose between proposed designs, tried the app, and reported problems to fix.

The author decided to document the entire process for transparency, so the work can be followed in the repository:

- [PROMPT_LOG.md](PROMPT_LOG.md) has every prompt word for word, except for removed personal data, with a summary of what was done.
- [DECISION_LOG.md](DECISION_LOG.md) has the major decisions, with the reasons and the alternatives.
- [CODE_REVIEW_LOG.md](CODE_REVIEW_LOG.md) has the problems that were found, also those that the author found, and how they were fixed.
- `.claude/skills` has the instructions that the assistant follows in this project.
- Commits made with the assistant name it as co-author.

The app itself does not use AI, and sends no data to any AI service.

## Documents

| File | Content |
| --- | --- |
| [SPECIFICATIONS.md](SPECIFICATIONS.md) | Course requirements and rules |
| [ARCHITECTURE.md](ARCHITECTURE.md) | How the app is built, phase by phase |
| [DESIGN.md](DESIGN.md) | How the interface looks and behaves |
| [DECISION_LOG.md](DECISION_LOG.md) | Major decisions and the reasons for them |
| [CODE_REVIEW_LOG.md](CODE_REVIEW_LOG.md) | Report of each code review |
| [PROMPT_LOG.md](PROMPT_LOG.md) | Prompts given to the AI assistant, and what was done |
| [SKILL_USAGE_LOG.md](SKILL_USAGE_LOG.md) | When the assistant's project skills were used |
| [SKILL_CHANGE_LOG.md](SKILL_CHANGE_LOG.md) | Changes to those skills |

## License

[MIT](LICENSE)
