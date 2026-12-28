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
- **Checked after the commit (prompt 35):** on GitHub's Linux computers, 265 tests pass with Python 3.13 and 3.14. The one that needs Windows is skipped.
- **Not checked:** macOS, because no such computer was available. A full disk and a power failure were not tried. A run of several hours is planned for phase 6
- **Result:** Ready to commit

| ID | Severity | Where | Finding | Status | Fix |
| --- | --- | --- | --- | --- | --- |
| 3.1 | Minor | `tests/test_storage.py` | No test fails if samples are kept for another time than 30 days, because the tests use the same constant | Fixed | The tests now contain the planned times |
| 3.2 | Minor | `tests/test_storage.py` | No test fails if reading a long interval blocks the saving | Fixed | Added `test_given_busy_reader_when_adding_then_does_not_wait` |
| 3.3 | Major | `resource_monitor/storage.py`, `HistoryReader.read` | Short intervals were grouped by exact seconds. Samples are a little uneven, so some groups held two samples and others none, which would look like gaps. Seven real samples became five points | Fixed | Each sample is its own point when there is room for one per second. Added `test_given_uneven_times_when_reading_then_keeps_each_sample` |

## Review 4: phase 4, historical data visualization

- **Date:** 2026-12-26 22:37
- **Prompt:** 36, 37, 38, 39
- **Reviewed:** `history_view.py`, `history_graph.py`, the history thread in `workers.py`, the additions to `storage.py`, the tabs in `main_window.py`, `typings/`, `tests/`, and the documents
- **Checks:** 391 tests pass with Python 3.14. They also pass with 3.13, in a new environment. Coverage is 99%; only the line that starts the app and one branch that cannot occur are left out. Pyright, Ruff, and the character check pass. Before prompt 37, the tests caught all 22 errors that were planted in copies of the code, two of them only since findings 4.7 and 4.8 were fixed. The real app, run with a temporary data folder and a database with a year of data, showed the history and closed in 54 ms while a year was being read. Screenshots were checked in both themes and at the normal and the minimum size
- **Checked after the commit (prompt 40):** on GitHub's Linux computers, 390 tests pass with Python 3.13 and 3.14. The one that needs Windows is skipped.
- **Not checked:** macOS, because no such computer was available. A clock change was not tried, because the time axis comes from PyQtGraph, whose code calculates the local time of each label separately. One existing test, about a locked database, failed once in an early run and in none of 75 repetitions under load; the reason is not known
- **Result:** Ready to commit

| ID | Severity | Where | Finding | Status | Fix |
| --- | --- | --- | --- | --- | --- |
| 4.1 | Major | `history_view.py`, interval buttons | Clicking Hour, Day, Week, Month, or Year raised an error and did nothing | Fixed | The buttons call the right function; tested with keys and clicks |
| 4.2 | Major | `history_graph.py`, line in the graph | The values at the line were those of the nearest point, which could be the next minute instead of the one under the line | Fixed | Averages are drawn in the middle of the time they cover, so the nearest point is the right one; tested around the limit of a minute |
| 4.3 | Minor | `history_view.py`, custom interval | If the end was the current minute, the whole interval moved up to a minute into the past | Fixed | The offered end is not rounded up any more, so it cannot be in the future; see 4.15 |
| 4.4 | Minor | `history_graph.py`, drawing | Moving the graphs of a month took 85 ms, most of it for the area between the lowest and highest values | Fixed | The area is drawn as bars; moving takes 46 ms |
| 4.5 | Minor | `history_graph.py`, line in the graph | In a narrow window, the values of disk and network were cut off | Fixed | The second value is at the bottom, and long texts are shortened |
| 4.6 | Minor | `test_storage.py` | The test that interrupts a query could run forever if the interruption came between two queries | Fixed | It interrupts repeatedly, and the number of queries is limited |
| 4.7 | Minor | `test_history_graph.py` | The test for narrow graphs passed without the shortening of texts | Fixed | It checks that no text reaches the edge |
| 4.8 | Minor | `test_history_view.py` | No test noticed if every graph showed the times | Fixed | Added one |
| 4.9 | Major | `history_graph.py`, line in the graph | Found by the user: the time at the line was that of the last point, so it did not fit the times below the graph | Fixed | Shows the exact time of the line, and marks the point that has the values, with tests |
| 4.10 | Minor | `history_graph.py`, drawing | Found by the user: the area between the lowest and highest values could hardly be seen behind the line, and nothing explained it | Fixed | The line is thinner in front of an area, and a text says what is shown |
| 4.11 | Minor | `history_view.py`, custom interval | Found by the user: impossible times could not be entered, without a reason | Fixed | Any time can be entered, and the dialog explains the problem when a field is finished, with tests |
| 4.12 | Minor | `widgets.py`, buttons | Found by the user: a frame stayed on the button that was clicked last, also while using shortcut keys | Fixed | Only the Tab key selects a button, with tests |
| 4.13 | Minor | `main_window.py`, pause button | Found by the user: the disabled button was in the way on the History page | Fixed | It is hidden there, with a test |
| 4.14 | Minor | `widgets.py`, buttons | Found by the user: Enter did not click the selected button, only Space did | Fixed | Both do, with tests |
| 4.15 | Minor | `history_view.py`, custom interval | Found by the user: the dialog offered an end that was a minute later than the one on the page, because it was rounded up | Fixed | Both show the same minute, and an unchanged field keeps its exact time, with tests |
| 4.16 | Minor | `typings/pyqtgraph/__init__.pyi` | Found by the user: VS Code showed eight errors, because Pylance does not accept `= ...` as a default value. Pyright on the command line does | Fixed | The functions are described without defaults; VS Code shows no errors with the file open |

## Review 5: phase 5, exporting graphs and reports

- **Date:** 2026-12-27 01:08
- **Prompt:** 41, 42
- **Reviewed:** `export.py`, the export in `main_window.py`, the additions to `history_view.py`, `history_graph.py`, and `theme.py`, `tests/`, and the documents
- **Checks:** 437 tests pass with Python 3.14 and 3.13. Coverage is 99%; only the line that starts the app and one branch that cannot occur are left out. Pyright, Ruff, and the character check pass. The tests caught 14 of 15 errors that were planted in copies of the code, and the last one does not change any result. The real app, run with a temporary data folder, exported both pages and closed normally. A file that another program had open was reported and stayed as it was. The save dialog of Windows was operated by a script for both file types. PDF and JPEG files with four graphs and with one were looked at, and memory did not grow over 45 exports
- **Checked after the commit (prompt 43):** on GitHub's Linux computers, 436 tests pass with Python 3.13 and 3.14. The one that needs Windows is skipped.
- **Not checked:** macOS, because no such computer was available. No page was printed on paper
- **Result:** Ready to commit

| ID | Severity | Where | Finding | Status | Fix |
| --- | --- | --- | --- | --- | --- |
| 5.1 | Minor | `main_window.py`, export | The reason why nothing can be exported stayed until the next export, also when it was no longer true | Fixed | It disappears after 10 seconds, with a test |
| 5.2 | Minor | `main_window.py`, export | If the file was open in another program, the message said only "Access is denied" and to choose another name | Fixed | It also says to close the file, with a test |
| 5.3 | Minor | `DESIGN.md`, layout | Found by the user: the sketch of the History page did not show the Export button, because it left out the header | Fixed | The sketch includes the header |

## Review 6: phase 6, testing, performance, and refinement

- **Date:** 2026-12-27 12:13
- **Prompt:** 44, 46, 47, 49, 50
- **Reviewed:** the hourly summaries in `storage.py`, the narrow layout in `live_view.py` and `main_window.py`, the changes to `history_graph.py`, `formatting.py`, and `__init__.py`, `tests/`, and the documents. For the findings, the whole app was measured with a full database
- **Checks:** 450 tests pass with Python 3.14 and 3.13. Coverage with 3.14 is 100% of lines and branches, without the line that starts the app, which `pyproject.toml` leaves out. Pyright, Ruff, and the character check pass. The tests caught all 16 errors that were planted in copies of the code. The real app ran 5 minutes with a full database at 25 times the normal speed, while a script changed pages, intervals, and themes. After 7,974 samples, as many as in 2.2 hours, it used between 102 and 106 MB of reserved memory, had no more handles than at the start, had logged no error, and closed in 0.7 s. Reading metrics, reading programs, saving, and drawing were also repeated alone, up to 154,000 times, and their memory did not grow at all. The test about a locked database, which failed once in phase 4, passed 80 times. Screenshots were checked at the normal, the smallest, and a tall narrow size
- **Checked after the commit (prompt 48):** on GitHub's Linux computers, 449 tests pass with Python 3.13 and 3.14. The one that needs Windows is skipped.
- **Not checked:** macOS, because no such computer was available
- **Checked after fixing 6.7 to 6.11 (prompt 49):** 469 tests pass with Python 3.14 and 3.13, with 100% coverage in 3.14. Pyright, Ruff, and the character check pass. The statistics of 4,000 random intervals were the same as those calculated directly from the samples. The tests caught 11 of 12 planted errors; a test was added for the last one, a gap in the image of a PDF. The two tests of the whole app passed 15 times in a row. The History page and the exported page were looked at, and a PDF was opened with the PDF reader of Windows.
- **Checked after fixing 6.12 to 6.15 (prompt 50):** 477 tests pass with Python 3.14 and 3.13, with 100% coverage in 3.14, and all other checks pass. The window was looked at in both themes after changing its size, and PDF and JPEG files of both pages were looked at
- **Checked after the commit (prompt 53):** on GitHub's Linux computers, 476 tests pass with Python 3.13 and 3.14. The one that needs Windows is skipped.
- **Checked with a long run (prompt 56):** the user ran the app for 6.1 hours at normal speed and saw no problems. The computer slept for 19 minutes, and samples continued in the second in which it woke up. In the database, 3 of about 22,076 samples are missing outside this gap, all within 15 seconds in which the CPU load reached 99%, no value is missing, and all summaries of minutes and hours fit the samples in the count and the highest value of the CPU load. No error was logged. The memory was not measured
- **Result:** Ready to commit. In prompt 47, the user had decided to commit phase 6 first, and to fix findings 6.7 to 6.11 in a new session

| ID | Severity | Where | Finding | Status | Fix |
| --- | --- | --- | --- | --- | --- |
| 6.1 | Major | `storage.py`, `HistoryReader.read` | Showing a year took 2.7 s with a full database | Fixed | Added summaries of hours; it takes 75 ms. Tests cover reading them, deleting them, and adding them to existing databases |
| 6.2 | Major | `main_window.py`, `live_view.py` | In windows narrower than about 1,000 pixels, the Export button and the network graph were cut off, and the page had to be scrolled sideways | Fixed | The panels are below each other, with tests |
| 6.3 | Minor | `resource_monitor/__init__.py` | NumPy reserved about 235 MB of memory and started 7 threads for calculations that the app never does | Fixed | Limited to one thread, with a test |
| 6.4 | Minor | `history_graph.py`, `set_interval` | Every graph was painted twice for each step of scrolling | Fixed | Painted once, with a test; scrolling a month takes 67 instead of 75 ms |
| 6.5 | Minor | `formatting.py`, `format_width` | Whole hours were shown with a useless decimal, such as "9.0 h" | Fixed | Shows "9 h", with a test |
| 6.6 | Minor | `live_view.py`, `CoreGrid` | One branch could never occur, so coverage was not complete | Fixed | Simplified the code |
| 6.7 | Major | `history_view.py`, `export.py` | Found by comparing with the course requirements: the used disk space is saved, but shown only on the Live page, not in the history or in exports | Fixed | The Disk table has a column for it on the History page and in exports, with tests |
| 6.8 | Major | `storage.py`, `HistoryReader.read` | Statistics can include values from outside the interval: up to an hour for more than 60 days, and up to a minute for shorter ones read from the minutes. In a test, the highest value was 99% instead of 10% | Fixed | The incomplete minutes and hours at the limits are read from finer tables, with tests. A year still takes about 70 ms. Limits older than 30 days are exact to the minute, because the samples are deleted |
| 6.9 | Minor | `tests/` | No test covers the whole way from reading metrics to saving and showing them | Fixed | `test_integration.py` runs the real app with its threads and a temporary database, also after a restart |
| 6.10 | Minor | `main_window.py`, export | The window does not react for about half a second during an export | Fixed | A thread saves the file. The window still waits about 0.3 s while the page is drawn, which only the main thread can do, with tests |
| 6.11 | Minor | `tests/` | 12 helper functions inside tests have no docstring | Fixed | All have one, checked with a script |
| 6.12 | Minor | `live_view.py`, `_arrange` | Found by the user: after the window had been narrow, a gap stayed below Memory, Disk, and Network | Fixed | Empty rows no longer keep their share of the height, with a test |
| 6.13 | Minor | `main_window.py`, header | Found by the user: the two tabs looked like buttons | Fixed | They are drawn as tabs, and Ctrl+Tab switches between them, with tests |
| 6.14 | Minor | `export.py` | Found by the user: a PDF contained a picture of the graphs | Fixed | It contains lines and text, with a test |
| 6.15 | Major | `export.py` | Found by the user: much of the Live page was missing in its export | Fixed | The file has all panels of the page, with tests |
