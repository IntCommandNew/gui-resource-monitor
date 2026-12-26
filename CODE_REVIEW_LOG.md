# Code review log

One report for each code review. Every finding must be fixed, or accepted by the user, before the code is committed. The review steps are in `.claude/skills/reviewing-phase/SKILL.md`, and prompt numbers refer to `PROMPT_LOG.md`.

## Review 1: phase 1, resource data collection

- **Date:** 2026-12-26 17:49
- **Prompt:** 22
- **Reviewed:** the package `resource_monitor`, `tests/`, both requirements files, `pyproject.toml`, and the plan
- **Checks:** 72 tests pass, with 99% coverage (only the line that starts the app is left out). Ruff and the character check pass. Before the test for finding 1.1 was added, the other 71 tests also passed in new environments with Python 3.14 and 3.13. The real app printed samples on time and stopped with exit code 0 after a real Ctrl+C. Memory stayed at about 28 MB over 1,500 readings. The Windows process list matched psutil for all 286 processes, except for one name that Windows spells differently and the creation time of `System`, which Windows does not report.
- **Checks repeated in prompt 24**, after the tests were restructured: 79 tests pass with the same coverage, Pyright reports no errors in strict mode, and the tests caught all five errors that were planted in a copy of the code.
- **Checked after the commit (prompt 26):** on GitHub's Linux computers, 78 tests pass with Python 3.13 and 3.14. The one that needs Windows is skipped.
- **Not checked:** macOS, because no such computer was available. The psutil path for other systems was tested with replaced values, and compared with the Windows path on this computer.
- **Result:** Ready to commit

| ID | Severity | Where | Finding | Status | Fix |
| --- | --- | --- | --- | --- | --- |
| 1.1 | Minor | `resource_monitor/__main__.py`, `main` | Unprintable characters in a program name are replaced so that they cannot stop the app, but no test covered this | Fixed | Added `test_given_unprintable_name_when_printing_then_replaces_characters` |
| 1.2 | Minor | `ARCHITECTURE.md`, Details | The plan promised to show whether the battery is charging, but psutil only reports whether the computer is plugged in | Fixed | Corrected the plan, and named the field `power_plugged` |
| 1.3 | Minor | `resource_monitor/`, `tests/` | Pyright reported 45 errors in strict mode, two of them in `check_ascii.py`, mostly missing types and tests that used private functions (reported by the user) | Fixed | Added the types, and changed the tests to use only public functions |

## Review 2: phase 2, GUI design and real-time display

- **Date:** 2026-12-26 19:57
- **Prompt:** 31
- **Reviewed:** `workers.py`, `ui/`, `__main__.py`, the statistics in `history.py`, `tests/`, both requirements files, and the workflow
- **Checks:** 209 tests pass with Python 3.14 and, in a new environment, with 3.13. Coverage is 99%; only the line that starts the app and one branch that cannot occur are left out. Pyright, Ruff, and the character check pass. The tests catch all twelve errors that were planted in copies of the code, two of them only since findings 2.2 and 2.3 were fixed. The real app showed real metrics, used about 2% of one CPU core and 98 MB of memory, and ended with exit code 0 less than half a second after its window was closed. Screenshots were checked in both themes, at 100% and 150% display scaling, maximized, and at the minimum size
- **Checks repeated in prompt 32**, after findings 2.4 to 2.7 were fixed: 227 tests pass with both Python versions, and Pyright, Ruff, and the character check pass. The tests for these findings failed before the fixes. The real app printed nothing to the terminal
- **Checked after the commit (prompt 33):** the tests pass on GitHub's Linux computers with Python 3.13 and 3.14.
- **Not checked:** macOS, because no such computer was available. A run of several hours is planned for phase 6
- **Result:** Ready to commit

| ID | Severity | Where | Finding | Status | Fix |
| --- | --- | --- | --- | --- | --- |
| 2.1 | Minor | `resource_monitor/ui/graph.py`, `DotGraph` | The scales of disk and network say "MB" although the values are "MB/s" | Fixed | Added "/s", and `test_given_rates_when_showing_then_scale_has_unit` |
| 2.2 | Minor | `tests/test_history.py` | No test fails if zeros are left out of the average | Fixed | Added `test_given_zeros_when_summarizing_then_counts_them` |
| 2.3 | Minor | `tests/test_main_window.py` | No test fails if the window warns about missing data only once | Fixed | Added `test_given_recovery_when_samples_stop_again_then_says_so_again` |
| 2.4 | Minor | `resource_monitor/__main__.py`, `main` | Qt prints a warning about the color profile of the user's screen at every start (reported by the user) | Fixed | Turned off that one kind of warning, because the app does not use the profile. Added `test_given_unreadable_screen_profile_when_starting_then_is_quiet` |
| 2.5 | Minor | `resource_monitor/ui/widgets.py`, `KeyButton` | At 125%, 150%, and 175% display scaling, the left side of the frame disappears at some positions (reported by the user) | Fixed | Drew the frame as a filled box. Added `test_given_scaling_when_focused_then_frame_is_complete` |
| 2.6 | Minor | `resource_monitor/ui/widgets.py`, `KeyButton` | The shortcut keys on the buttons move when a text changes (reported by the user) | Fixed | Buttons have room for their longest text. Added `test_given_shorter_text_when_changing_then_size_stays` |
| 2.7 | Minor | `resource_monitor/ui/main_window.py` | Hiding the line in the graphs with Esc has no lasting effect, because the next mouse movement shows it again (reported by the user) | Fixed | Replaced Esc with a button that turns the line on and off, and added tests for the mouse, the keys, and the saved setting |

## Review 3: phase 3, data storage and historical logging

- **Date:** 2026-12-26 21:12
- **Prompt:** 34
- **Reviewed:** `storage.py`, saving in `workers.py`, the log file in `__main__.py`, the new message in `main_window.py`, `tests/`, and the documents
- **Checks:** 266 tests pass with Python 3.14 and, in a new environment, with 3.13. Coverage is 99%; only the line that starts the app and one branch that cannot occur are left out. Pyright, Ruff, and the character check pass. The tests catch all 21 errors that were planted in copies of the code, two of them only since findings 3.1 and 3.2 were fixed. The real app, run with a temporary data folder, saved samples, kept them after a restart, and kept them after its process was ended abruptly. With a damaged database it kept running, showed the reason, and logged it. Screenshots were checked at the normal and the minimum size. Speed and size were measured with full tables and are in `ARCHITECTURE.md`
- **Not checked:** Linux, because GitHub runs those tests only after a push. macOS, because no such computer was available. A full disk and a power failure were not tried. A run of several hours is planned for phase 6
- **Result:** Ready to commit

| ID | Severity | Where | Finding | Status | Fix |
| --- | --- | --- | --- | --- | --- |
| 3.1 | Minor | `tests/test_storage.py` | No test fails if samples are kept for another time than 30 days, because the tests use the same constant | Fixed | The tests now contain the planned times |
| 3.2 | Minor | `tests/test_storage.py` | No test fails if reading a long interval blocks the saving | Fixed | Added `test_given_busy_reader_when_adding_then_does_not_wait` |
| 3.3 | Major | `resource_monitor/storage.py`, `HistoryReader.read` | Short intervals were grouped by exact seconds. Samples are a little uneven, so some groups held two samples and others none, which would look like gaps. Seven real samples became five points | Fixed | Each sample is its own point when there is room for one per second. Added `test_given_uneven_times_when_reading_then_keeps_each_sample` |
