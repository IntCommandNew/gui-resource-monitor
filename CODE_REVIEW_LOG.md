# Code review log

One report for each code review. Every finding must be fixed, or accepted by the user, before the code is committed. The review steps are in `.claude/skills/reviewing-phase/SKILL.md`, and prompt numbers refer to `PROMPT_LOG.md`.

## Review 1: phase 1, resource data collection

- **Date:** 2026-12-26 17:49
- **Prompt:** 22
- **Reviewed:** the package `resource_monitor`, `tests/`, both requirements files, `pyproject.toml`, and the plan
- **Checks:** 72 tests pass, with 99% coverage (only the line that starts the app is left out). Ruff and the character check pass. Before the test for finding 1.1 was added, the other 71 tests also passed in new environments with Python 3.14 and 3.13. The real app printed samples on time and stopped with exit code 0 after a real Ctrl+C. Memory stayed at about 28 MB over 1,500 readings. The Windows process list matched psutil for all 286 processes, except for one name that Windows spells differently and the creation time of `System`, which Windows does not report.
- **Checks repeated in prompt 24**, after the tests were restructured: 79 tests pass with the same coverage, Pyright reports no errors in strict mode, and the tests caught all five errors that were planted in a copy of the code.
- **Not checked:** Linux and macOS, because no such computer was available. The workflow `.github/workflows/tests.yml`, added in prompt 23, runs the tests on Linux after the first push. The psutil path for them was tested with replaced values, and compared with the Windows path on this computer.
- **Result:** Ready to commit

| ID | Severity | Where | Finding | Status | Fix |
| --- | --- | --- | --- | --- | --- |
| 1.1 | Minor | `resource_monitor/__main__.py`, `main` | Unprintable characters in a program name are replaced so that they cannot stop the app, but no test covered this | Fixed | Added `test_given_unprintable_name_when_printing_then_replaces_characters` |
| 1.2 | Minor | `ARCHITECTURE.md`, Details | The plan promised to show whether the battery is charging, but psutil only reports whether the computer is plugged in | Fixed | Corrected the plan, and named the field `power_plugged` |
| 1.3 | Minor | `resource_monitor/`, `tests/` | Pyright reported 45 errors in strict mode, two of them in `check_ascii.py`, mostly missing types and tests that used private functions (reported by the user) | Fixed | Added the types, and changed the tests to use only public functions |
