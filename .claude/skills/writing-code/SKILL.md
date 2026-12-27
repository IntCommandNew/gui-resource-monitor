---
name: writing-code
description: Rules for writing or changing code in the gui-resource-monitor project. Use whenever creating, editing, refactoring, or fixing Python code, Qt style sheets, SQL, scripts, or tool settings here, even if the user does not mention a skill.
---

# Writing code

## Context

Last checked: 2026-12-27.

- **Project:** desktop app that shows live and past CPU, memory, disk, and network usage. Requirements are in `SPECIFICATIONS.md`.
- **Phase:** phases 1 (collection), 2 (live window), 3 (storage), 4 (history), 5 (export), and 6 (refinement) are built.
- **Python:** 3.14 in `.venv`. The code must also run on 3.13, so do not use features that only 3.14 has.
- **Stack:** psutil, PySide6 (`PySide6-Essentials`), QThread with signals. sqlite3, and PyQtGraph with numpy for the history and its export. The live graphs are drawn with `QPainter`.
- **PyQtGraph:** it has no types, so add each part that you use to `typings/pyqtgraph/__init__.pyi`. Do not write `= ...` as a default there: VS Code's Pylance reports it as an error, although Pyright accepts it. Use `overload` instead. Draw areas with `BarGraphItem`, which was four times as fast as thick lines. A grid on the vertical axis cuts its labels. Call `prepareForPaint` of the view box after changing its range, because Qt otherwise paints twice.
- **Signals:** send timestamps inside an object such as `Interval`, because a signal with `int` holds only 32 bits. `clicked` calls a `functools.partial` without its `checked` argument.
- **Storage:** `HistoryWriter` belongs to the sampling thread. `HistoryReader` belongs to the history thread, which answers only the newest request. It reads the incomplete minutes and hours at the limits of an interval from finer tables. Summaries of minutes and hours are updated with each sample, and missing hours are added when the database is opened. A gap is a distance between points of clearly more than twice the width of the series.
- **Export:** `export.py` lays out a page of widgets that is never shown: a `LiveView`, or graphs and tables of the history. `draw_report` renders it in the main thread, straight into a `QPdfWriter`, or to a `QImage` for JPEG. `ExportThread` then calls `save_page`. In a PDF, regular and bold text need separate font files, so use `make_paper_font`, and widgets must not cache their content as an image. Cosmetic pens do not grow with the resolution, so `HistoryGraph` has a `line_scale`. `QPainter` keeps Python's lock, so a thread does not help while it draws. Write JPEG with `QImageWriter`, because the types of `QImage.save` are wrong for a buffer.
- **Memory:** `resource_monitor/__init__.py` limits the threads of NumPy's matrix library, which reserves about 30 MB for each. Keep this before any import of NumPy.
- **Packages:** exact versions in `requirements.txt` (to run) and `requirements-dev.txt` (to test and check). Add a package in the phase that first uses it.
- **Tool settings:** `pyproject.toml`. Pyright and VS Code both read the strict mode from there.
- **Architecture:** follow `ARCHITECTURE.md`, approved by the user: folder structure, module names, and data flow. Processes are read with `NtQuerySystemInformation` through `ctypes` on Windows, because psutil took 1.8 s for the same data. Create `Collector` in the thread that uses it, because psutil remembers earlier CPU times separately for each thread.

## Rules

1. Read the surrounding code and the relevant part of `SPECIFICATIONS.md` first.
2. Write the simplest code that meets the requirement. Do not add options, layers, or packages that nothing uses yet.
3. Follow PEP 8 (style), PEP 257 (docstrings), and PEP 484 (type hints). Lines hold at most 79 characters, comments and docstrings 72.
4. Type every function signature. Use built-in generics and `X | None`. The code passes Pyright in strict mode, so give empty lists and dictionaries a type: `names: list[str] = []`.
5. Use `pathlib` for paths, `logging` instead of `print` in the app, and named constants instead of unexplained numbers.
6. Catch only the exceptions you can handle. Never hide an error silently.
7. Pass SQL values as parameters, never through string formatting.

### Threads and speed

- Only the main thread may touch widgets. Workers send data to it through signals.
- Do not block the main thread with sampling, database work, or sleeping.
- An SQLite connection belongs to the thread that opened it.
- Stop worker threads cleanly when the app closes.
- Update existing curves with `setData`. Do not clear and redraw plots.
- Put a limit on every in-memory history, for example `deque(maxlen=...)`.
- Store timestamps in UTC and convert to local time only for display.

### Characters

Code files contain only characters that a standard keyboard can type (printable ASCII). Write any other character as an escape, and name it when the meaning is not obvious:

```python
DEGREE_SIGN = "\u00b0"
UP_ARROW = "\N{UPWARDS ARROW}"
```

This includes comments and docstrings: use plain quotes, `-`, and `...`. For symbols in the interface, prefer an SVG icon to a character.

## Checks

Run these from the repository root and fix what they report:

```powershell
.\.venv\Scripts\python.exe -m ruff check --fix .
.\.venv\Scripts\python.exe -m pyright
.\.venv\Scripts\python.exe .claude\skills\writing-code\scripts\check_ascii.py
```

Pyright skips `.claude`, so check a script there in VS Code or in a copy.

Silence a rule only for a real reason, on that one line, with a comment that explains it.

Then apply the `testing` skill to the behavior you changed and the `writing-documentation` skill to its docstrings. Finish with the steps in `.claude/skills/MAINTENANCE.md`.
