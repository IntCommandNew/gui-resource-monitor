---
name: testing
description: Rules for writing and running tests in the gui-resource-monitor project. Use whenever adding or changing behavior, fixing a bug, writing or running tests, or measuring coverage or speed here, from the first phase onwards, even if the user does not mention a skill.
---

# Testing

## Context

Last checked: 2026-12-27.

- **Phase:** phases 1 (collection), 2 (live window), 3 (storage), 4 (history), 5 (export), and 6 (refinement) are built, with tests in `tests/`. Shared values are in `tests/samples.py`. The tests for `check_sensitive.py` are next to that script in `.claude/skills/writing-documents/scripts`, and run only when that folder is named. Tests grow with every phase, although the course lists testing under phase 6.
- **Required by phase 6:** unit and integration tests for collection, storage, and display, and complete coverage. Coverage is 100% of lines and branches, so every new line needs a test.
- **Tools:** pytest, pytest-qt, and pytest-cov in `.venv` (Python 3.14). Settings are in `pyproject.toml`. `tests/conftest.py` makes Qt draw into memory (`offscreen`), so no windows appear.
- **Speed:** the measured times are in `ARCHITECTURE.md`. Compare two variants in the same run, because the times change with the load and the battery of the computer.
- **On GitHub:** `.github/workflows/tests.yml` runs the tests on Linux at every push, with Python 3.13 and 3.14. Tests must pass there too, so skip the ones that need Windows with `skipif`. The workflow installs Qt's system libraries. The tests passed there after phase 6. The changes of prompts 49 and 50 have not run there yet.
- **Not covered on purpose:** the `if __name__ == "__main__"` line, which `pyproject.toml` leaves out of the coverage. Run the real app to check it.
- **Structure:** follow `ARCHITECTURE.md`, approved by the user: tests in `tests/`, one file per module, `test_integration.py` for the whole app, and the package `resource_monitor`.

## Rules

1. Write tests in the same phase as the code. A phase is not finished until its tests pass.
2. For a bug, first write a test that fails because of it, then fix it.
3. Test behavior that a caller or user can see, not private details.
4. Cover normal use, limits (empty, one, very many), and failures (sensor error, locked or missing database, invalid interval, unwritable export path).
5. Name tests after the behavior, as `test_given_<state>_when_<action>_then_<expected>`, in lowercase because of PEP 8. Put them in a class `Test<ClassUnderTest>`, or `Test<FunctionUnderTest>` for a function.
6. Tests must not depend on order, real time, the real machine's load, the network, or the user's own data.
7. Test one behavior in each test. Separate arrange, act, and assert with blank lines.
8. Do not use `if` or loops in a test. Use `pytest.mark.parametrize` for variants of the input, and a helper function for repeated work.
9. Write fakes by hand, as classes or functions. Do not use a mocking library. pytest's `monkeypatch` puts them in place.
10. Do not call private functions of the app. Replacing one with `monkeypatch` is allowed at the border to the operating system.

```python
class TestHistory:
    """Tests for `History`."""

    def test_given_full_history_when_adding_then_oldest_is_dropped(
        self,
    ) -> None:
        """The size limit holds, and the newest samples stay."""
        history = make_history(max_samples=3, count=1000)

        history.add(make_sample(1000))

        assert history.samples()[0] == make_sample(998)
```

### Techniques

- **Metrics:** replace the psutil calls, the Windows process call, and the clock with fixed values. Keep one small test that uses the real psutil and checks only types and ranges.
- **Database:** use a new SQLite file in `tmp_path`. Lock it with `BEGIN IMMEDIATE` on a second connection. Tests that start the app must replace `data_folder`, so that the user's own history is not touched.
- **Interface:** use `qtbot`. Press keys and buttons with `QTest`, because the same functions of `qtbot` have no types. Register widgets with `qtbot.addWidget`, and wait with `qtbot.waitSignal` or `waitUntil`, never with `sleep`.
- **Threads:** test the worker's logic directly, then add one test that starts and stops the real thread. Check that thread code appears in the coverage report.
- **Whole app:** `tests/test_integration.py` runs `main` with the real threads. An action that fails there must still close the window, or the test never ends.
- **Mouse on a history graph:** send `QMouseEvent` and `QWheelEvent` to `graph.viewport()`, as in `tests/test_history_graph.py`. PyQtGraph lays out its axes late, so wait for sizes with `waitUntil`.
- **Exports:** a thread saves the file, so wait until the message "Exporting to" is gone. Check that the file opens and has the expected type and size, then look at one real export yourself. `Windows.Data.Pdf` can turn a PDF into an image, through PowerShell. In `offscreen` mode, Qt shows its own save dialog: find the `QFileDialog`, call `selectFile` and `accept`. The Windows dialog is not covered by the tests, so try it when the export changes.
- **Screenshots:** Qt's `offscreen` mode has no fonts on this machine and shows text as boxes. To check appearance, use the normal Windows mode with `Qt.WA_DontShowOnScreen`.

## Running the tests

```powershell
.\.venv\Scripts\python.exe -m pytest
```

- While working, run the tests for what you changed. Before a review or commit, run everything with `--cov --cov-branch --cov-report=term-missing`.
- Treat coverage as a way to find untested behavior. Do not write tests without real checks just to raise it.
- Run groups of test files at the same time, each with its own `--basetemp` and `COVERAGE_FILE`, and join the results with `coverage combine`. This takes about 17 s instead of 40 s.
- Keep the suite fast. Find slow tests with `--durations=10`.
- Never delete, skip, or weaken a test to make it pass. Report failures with their output.

Tests are code, so the `writing-code` and `writing-documentation` skills apply to them. Finish with the steps in `.claude/skills/MAINTENANCE.md`.
