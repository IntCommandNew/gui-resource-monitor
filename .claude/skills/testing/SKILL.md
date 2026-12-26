---
name: testing
description: Rules for writing and running tests in the gui-resource-monitor project. Use whenever adding or changing behavior, fixing a bug, writing or running tests, or measuring coverage or speed here, from the first phase onwards, even if the user does not mention a skill.
---

# Testing

## Context

Last checked: 2026-12-26.

- **Phase:** planning. The only tests so far are for `check_sensitive.py`, next to that script in `.claude/skills/writing-documents/scripts`. pytest skips that folder unless it is named. Tests of the app start in phase 1 and grow with every phase, although the course lists testing under phase 6.
- **Required by phase 6:** unit and integration tests for collection, storage, and display, and complete coverage.
- **Tools:** pytest, pytest-qt, and pytest-cov in `.venv` (Python 3.14).
- **Speed measured in planning:** about 6 ms to draw 300 live points and 36 ms to draw a week of one-second samples.
- **Structure:** follow `ARCHITECTURE.md`, approved by the user: tests in `tests/`, one file per module, and the package `resource_monitor`.

## Rules

1. Write tests in the same phase as the code. A phase is not finished until its tests pass.
2. For a bug, first write a test that fails because of it, then fix it.
3. Test behavior that a caller or user can see, not private details.
4. Cover normal use, limits (empty, one, very many), and failures (sensor error, locked or missing database, invalid interval, unwritable export path).
5. Name tests after the behavior: `test_history_drops_oldest_sample_when_full`.
6. Tests must not depend on order, real time, the real machine's load, the network, or the user's own data.

### Techniques

- **Metrics:** replace the psutil calls, the Windows process call, and the clock with fixed values. Keep one small test that uses the real psutil and checks only types and ranges.
- **Database:** use a new SQLite file in `tmp_path`.
- **Interface:** use `qtbot`. Register widgets with `qtbot.addWidget`, and wait with `qtbot.waitSignal` or `waitUntil`, never with `sleep`.
- **Threads:** test the worker's logic directly, then add one test that starts and stops the real thread. Check that thread code appears in the coverage report.
- **Exports:** check that the file opens and has the expected type and size, then look at one real export yourself.
- **Screenshots:** Qt's `offscreen` mode has no fonts on this machine and shows text as boxes. To check appearance, use the normal Windows mode with `Qt.WA_DontShowOnScreen`.

## Running the tests

```powershell
.\.venv\Scripts\python.exe -m pytest
```

- While working, run the tests for what you changed. Before a review or commit, run everything with `--cov --cov-branch --cov-report=term-missing`.
- Treat coverage as a way to find untested behavior. Do not write tests without real checks just to raise it.
- Keep the suite fast. Find slow tests with `--durations=10`.
- Never delete, skip, or weaken a test to make it pass. Report failures with their output.

Tests are code, so the `writing-code` and `writing-documentation` skills apply to them. Finish with the steps in `.claude/skills/MAINTENANCE.md`.
