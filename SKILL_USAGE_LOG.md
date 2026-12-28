# Skill usage log

One row for each project skill used in a prompt. The skills are in `.claude/skills`, and prompt numbers refer to `PROMPT_LOG.md`.

| Time | Prompt | Skill | Used for | Result |
| --- | --- | --- | --- | --- |
| 2026-12-26 15:49 | 8 | `writing-documents` | Checking the new Markdown files and the README | Read and followed directly, because the running session had not loaded the new skills yet |
| 2026-12-26 15:55 | 9 | `writing-documents` | Writing the log entries for this prompt | Loaded by name through the skill system for the first time |
| 2026-12-26 16:14 | 10 | `writing-code` | Writing `check_sensitive.py` | Ruff and the character check pass |
| 2026-12-26 16:14 | 10 | `writing-documentation` | Docstrings of the script and its tests | One long line found and fixed |
| 2026-12-26 16:14 | 10 | `testing` | Tests for `check_sensitive.py` | 20 tests pass |
| 2026-12-26 16:14 | 10 | `writing-documents` | Logs and skill files | Format and sensitive data checks pass |
| 2026-12-26 16:19 | 11 | `writing-documents` | Writing the log entries for this prompt | Format and sensitive data checks pass |
| 2026-12-26 16:23 | 12 | `writing-documents` | Writing the log entries for this prompt | Format and sensitive data checks pass |
| 2026-12-26 16:32 | 13 | `writing-documents` | Writing `DECISION_LOG.md` and the log entries | Format and sensitive data checks pass |
| 2026-12-26 16:40 | 14 | `writing-code` | Adding `.markdownlint.json` | The linter reports no issues with it |
| 2026-12-26 16:40 | 14 | `writing-documents` | Updating the decision log and the other logs | Format and sensitive data checks pass |
| 2026-12-26 16:43 | 15 | `writing-documents` | Log entries and the checks before the commit | All checks pass |
| 2026-12-26 16:46 | 16 | `writing-documents` | Writing `ARCHITECTURE.md`, `README.md`, and the logs | Format and sensitive data checks pass |
| 2026-12-26 17:09 | 17 | `writing-documents` | Updating the plan, the decision log, and the other logs | Format and sensitive data checks pass |
| 2026-12-26 17:19 | 18 | `writing-documents` | Updating the plan, the decision log, and the other logs | Format and sensitive data checks pass |
| 2026-12-26 17:26 | 19 | `writing-documents` | Clarifying the plan and the decision log | Format and sensitive data checks pass |
| 2026-12-26 17:35 | 20 | `writing-documents` | Checks before the commit, and writing `HANDOFF.md` | Checks pass before the commit |
| 2026-12-26 17:39 | 21 | `writing-documents` | Writing the log entries for this prompt | Format and sensitive data checks pass |
| 2026-12-26 17:49 | 22 | `writing-code` | Writing the package `resource_monitor` | Ruff and character checks pass |
| 2026-12-26 17:49 | 22 | `writing-documentation` | Docstrings and comments of the package and tests | Ruff's documentation rules pass |
| 2026-12-26 17:49 | 22 | `testing` | Writing and running the tests of phase 1 | 72 tests pass, 99% coverage |
| 2026-12-26 17:49 | 22 | `reviewing-phase` | Review 1, of phase 1 | 2 minor findings, both fixed |
| 2026-12-26 17:49 | 22 | `writing-documents` | Updating the README, the plan, the skills, and the logs | Format and sensitive data checks pass |
| 2026-12-26 18:07 | 23 | `testing` | Adding the Linux tests on GitHub | All tests pass on Windows; Linux runs after the first push |
| 2026-12-26 18:07 | 23 | `writing-code` | Writing the workflow file | Checks pass |
| 2026-12-26 18:07 | 23 | `writing-documents` | Updating the README, the plan, and the logs | Format and sensitive data checks pass |
| 2026-12-26 18:33 | 24 | `writing-code` | Fixing the errors from the strict type check | Pyright and Ruff report no errors |
| 2026-12-26 18:33 | 24 | `testing` | Renaming and restructuring all tests | 79 tests and 20 tests of the sensitive data check pass |
| 2026-12-26 18:33 | 24 | `writing-documentation` | Docstrings of the restructured tests | Ruff's documentation rules pass |
| 2026-12-26 18:33 | 24 | `writing-documents` | Updating the README, the skills, and the logs | Format and sensitive data checks pass |
| 2026-12-26 19:11 | 25 | `writing-documents` | Checks before the commit, and the log entry | Checks pass before the commit |
| 2026-12-26 19:17 | 26 | `testing` | First run of the tests on Linux | 78 pass, 1 skipped, with both Python versions |
| 2026-12-26 19:17 | 26 | `writing-documents` | Updating the plan, the review report, and the logs | Format and sensitive data checks pass |
| 2026-12-26 19:22 | 27 | `writing-documents` | Writing the log entry for this prompt | Format and sensitive data checks pass |
| 2026-12-26 19:23 | 28 | `writing-documents` | Writing the log entry for this prompt | Format and sensitive data checks pass |
| 2026-12-26 19:26 | 29 | `designing-ui` | Proposing the design of the live window | Mockups in both themes, waiting for the user's approval |
| 2026-12-26 19:26 | 29 | `writing-documents` | Writing the log entries for this prompt | Format and sensitive data checks pass |
| 2026-12-26 19:38 | 30 | `designing-ui` | Designing a second look inspired by terminal monitors | Mockups of both looks, waiting for the user's choice |
| 2026-12-26 19:38 | 30 | `writing-documents` | Updating the logs | Format and sensitive data checks pass |
| 2026-12-26 19:59 | 31 | `designing-ui` | Building the window and `DESIGN.md` | Checked with screenshots in both themes |
| 2026-12-26 19:59 | 31 | `writing-code` | Writing the thread and the interface | Ruff, Pyright, and the character check pass |
| 2026-12-26 19:59 | 31 | `writing-documentation` | Docstrings of the new modules and tests | Ruff's documentation rules pass |
| 2026-12-26 19:59 | 31 | `testing` | Tests for phase 2 | 209 tests pass, 99% coverage |
| 2026-12-26 19:59 | 31 | `reviewing-phase` | Review of phase 2 | Three minor findings, all fixed |
| 2026-12-26 19:59 | 31 | `writing-documents` | `DESIGN.md`, the README, the plan, and the logs | Format and sensitive data checks pass |
| 2026-12-26 20:22 | 32 | `designing-ui` | Fixing the buttons and adding the line button | Checked with a screenshot |
| 2026-12-26 20:22 | 32 | `writing-code` | Fixing the reported problems | Ruff, Pyright, and the character check pass |
| 2026-12-26 20:22 | 32 | `writing-documentation` | Docstrings of the changed code | Ruff's documentation rules pass |
| 2026-12-26 20:22 | 32 | `testing` | Tests that reproduce the problems | 227 tests pass |
| 2026-12-26 20:22 | 32 | `reviewing-phase` | Adding the problems to review 2 | Four minor findings, all fixed |
| 2026-12-26 20:22 | 32 | `writing-documents` | The README, `DESIGN.md`, and the logs | Format and sensitive data checks pass |
| 2026-12-26 20:59 | 33 | `writing-documents` | Checks before the commit, and the log entry | Checks pass before the commit |
| 2026-12-26 21:12 | 34 | `writing-code` | Writing the storage, the saving, and the log file | Ruff, Pyright, and the character check pass |
| 2026-12-26 21:12 | 34 | `writing-documentation` | Docstrings of the new code and tests | Ruff's documentation rules pass |
| 2026-12-26 21:12 | 34 | `testing` | Tests for phase 3 | 266 tests pass, 99% coverage |
| 2026-12-26 21:12 | 34 | `designing-ui` | The message that history is not being saved | Checked with screenshots at two sizes |
| 2026-12-26 21:12 | 34 | `reviewing-phase` | Review of phase 3 | One major and two minor findings, all fixed |
| 2026-12-26 21:12 | 34 | `writing-documents` | The README, the plan, `DESIGN.md`, and the logs | Format and sensitive data checks pass |
| 2026-12-26 22:06 | 35 | `writing-documents` | Checks before the commit, and the log entry | Checks pass before the commit |
| 2026-12-26 22:37 | 36 | `designing-ui` | Sketches for the user, and the history page | Layout agreed, checked with screenshots at two sizes |
| 2026-12-26 22:37 | 36 | `writing-code` | Writing the history thread, the graph, and the page | Ruff, Pyright, and the character check pass |
| 2026-12-26 22:37 | 36 | `writing-documentation` | Docstrings of the new code and tests | Ruff's documentation rules pass |
| 2026-12-26 22:37 | 36 | `testing` | Tests for phase 4 | 365 tests pass, 99% coverage |
| 2026-12-26 22:37 | 36 | `reviewing-phase` | Review of phase 4 | Two major and six minor findings, all fixed |
| 2026-12-26 22:37 | 36 | `writing-documents` | The README, the plan, `DESIGN.md`, and the logs | Format and sensitive data checks pass |
| 2026-12-26 23:28 | 37 | `designing-ui` | Changes to the buttons, the dialog, and the history graphs | Checked with screenshots, also of real data |
| 2026-12-26 23:28 | 37 | `writing-code` | The same changes | Ruff, Pyright, and the character check pass |
| 2026-12-26 23:28 | 37 | `writing-documentation` | Docstrings of the changed code | Ruff's documentation rules pass |
| 2026-12-26 23:28 | 37 | `testing` | Tests for the changed behavior | 386 tests pass, 99% coverage |
| 2026-12-26 23:28 | 37 | `reviewing-phase` | Adding the problems to review 4 | One major and four minor findings, all fixed |
| 2026-12-26 23:28 | 37 | `writing-documents` | The README, `DESIGN.md`, and the logs | Format and sensitive data checks pass |
| 2026-12-26 23:58 | 38 | `designing-ui` | The Enter key on buttons, and the times that the dialog offers | `DESIGN.md` updated |
| 2026-12-26 23:58 | 38 | `writing-code` | The same changes | Ruff, Pyright, and the character check pass |
| 2026-12-26 23:58 | 38 | `writing-documentation` | Docstrings of the changed code | Ruff's documentation rules pass |
| 2026-12-26 23:58 | 38 | `testing` | Tests for both changes | 391 tests pass, 99% coverage |
| 2026-12-26 23:58 | 38 | `reviewing-phase` | Adding the problems to review 4 | Two minor findings, both fixed |
| 2026-12-26 23:58 | 38 | `writing-documents` | The README, `DESIGN.md`, and the logs | Format and sensitive data checks pass |
| 2026-12-27 00:42 | 39 | `writing-code` | Correcting the types of PyQtGraph | Pylance, Pyright, and Ruff report nothing |
| 2026-12-27 00:42 | 39 | `reviewing-phase` | Adding the problem to review 4 | One minor finding, fixed |
| 2026-12-27 00:42 | 39 | `writing-documents` | A clearer sentence in `DESIGN.md`, and the logs | Format and sensitive data checks pass |
| 2026-12-27 00:48 | 40 | `writing-documents` | Checks before the commit, and the log entry | Checks pass before the commit |
| 2026-12-27 01:08 | 41 | `writing-code` | `export.py` and the export in the window | Ruff, Pyright, and the character check pass |
| 2026-12-27 01:08 | 41 | `designing-ui` | Design of the export, agreed with the user, and checks of files and screenshots | `DESIGN.md` describes it |
| 2026-12-27 01:08 | 41 | `writing-documentation` | Docstrings of the new code | Ruff's documentation rules pass |
| 2026-12-27 01:08 | 41 | `testing` | Tests for the export | 437 tests pass, 99% coverage |
| 2026-12-27 01:08 | 41 | `reviewing-phase` | Review 5 | Two minor findings, both fixed |
| 2026-12-27 01:08 | 41 | `writing-documents` | README, `ARCHITECTURE.md`, `DESIGN.md`, and the logs | Format and sensitive data checks pass |
| 2026-12-27 01:38 | 42 | `reviewing-phase` | Adding the problem to review 5 | One minor finding, fixed |
| 2026-12-27 01:38 | 42 | `writing-documents` | The sketch in `DESIGN.md`, and the logs | Format and sensitive data checks pass |
| 2026-12-27 01:40 | 43 | `writing-documents` | Checks before the commit, and the log entry | Checks pass before the commit |
| 2026-12-27 12:13 | 44 | `writing-code` | Hourly summaries, the narrow layout, and less memory and painting | Ruff, Pyright, and the character check pass |
| 2026-12-27 12:13 | 44 | `designing-ui` | The Live page in narrow windows | Checked with screenshots, `DESIGN.md` updated |
| 2026-12-27 12:13 | 44 | `writing-documentation` | Docstrings of the changed code | Ruff's documentation rules pass |
| 2026-12-27 12:13 | 44 | `testing` | Tests for the changes, planted errors, and a long run | 450 tests pass, 100% coverage |
| 2026-12-27 12:13 | 44 | `reviewing-phase` | Review 6 | Two major and four minor findings, all fixed |
| 2026-12-27 12:13 | 44 | `writing-documents` | README, `ARCHITECTURE.md`, `DESIGN.md`, and the logs | Format and sensitive data checks pass |
| 2026-12-27 12:34 | 45 | `writing-documents` | The log entry | Format and sensitive data checks pass |
| 2026-12-27 12:49 | 46 | `reviewing-phase` | Comparing the app with the course requirements | Weak points reported to the user, nothing changed yet |
| 2026-12-27 13:17 | 47 | `reviewing-phase` | Adding the points from prompt 46 to review 6 | Two major and three minor findings, open by decision of the user |
| 2026-12-27 13:17 | 47 | `writing-documents` | Checks before the commit, and the log entries | Checks pass before the commit |
| 2026-12-27 13:21 | 48 | `writing-documents` | The log entries after the push | Format and sensitive data checks pass |
| 2026-12-27 13:38 | 49 | `writing-code` | Exact limits of intervals, used disk space, and the export thread | Ruff, Pyright, and the character check pass |
| 2026-12-27 13:38 | 49 | `testing` | Tests for the fixes and for the whole app, planted errors, and measurements | 469 tests pass, 100% coverage |
| 2026-12-27 13:38 | 49 | `designing-ui` | The new column, and the message during an export | Checked with screenshots, `DESIGN.md` updated |
| 2026-12-27 13:38 | 49 | `writing-documentation` | Docstrings of the changed code and of 12 helpers in tests | Every function has one |
| 2026-12-27 13:38 | 49 | `reviewing-phase` | Closing findings 6.7 to 6.11 in review 6 | No open findings |
| 2026-12-27 13:38 | 49 | `writing-documents` | README, `ARCHITECTURE.md`, `DESIGN.md`, and the logs | Format and sensitive data checks pass |
| 2026-12-27 14:14 | 50 | `writing-code` | The gap, the tabs, and the new exports | Ruff, Pyright, and the character check pass |
| 2026-12-27 14:14 | 50 | `designing-ui` | The tabs, and the exported Live page | Checked with screenshots and real files, `DESIGN.md` updated |
| 2026-12-27 14:14 | 50 | `testing` | Tests for the changes | 477 tests pass, 100% coverage |
| 2026-12-27 14:14 | 50 | `writing-documentation` | Docstrings of the changed code | Every function has one |
| 2026-12-27 14:14 | 50 | `reviewing-phase` | Adding the four points of the user to review 6 | No open findings |
| 2026-12-27 14:14 | 50 | `writing-documents` | README, `ARCHITECTURE.md`, `DESIGN.md`, and the logs | Format and sensitive data checks pass |
| 2026-12-27 15:17 | 51 | `writing-documents` | The section about AI in the README, and the log entry | Format and sensitive data checks pass |
| 2026-12-27 15:20 | 52 | `writing-documents` | The reason for the logs in the README and in decision 8, and the log entry | Format and sensitive data checks pass |
| 2026-12-27 15:23 | 53 | `writing-documents` | Checks before the commit, and the log entry | Checks pass before the commit |
| 2026-12-27 15:30 | 54 | `writing-documents` | Reviewing all documents that are not logs | Outdated statements corrected, format and sensitive data checks pass |
| 2026-12-27 15:48 | 55 | `writing-documents` | Checks before the commit, and the log entry | Checks pass before the commit |
| 2026-12-28 17:22 | 56 | `reviewing-phase` | Checking the data of the long run | No problems found, review 6 updated |
| 2026-12-28 17:22 | 56 | `writing-documents` | `ARCHITECTURE.md` and the logs | Format and sensitive data checks pass |
| 2026-12-28 17:27 | 57 | `writing-documents` | The detail about missing samples in review 6, and the log entry | Format and sensitive data checks pass |
| 2026-12-28 17:35 | 58 | `writing-documents` | Checks before the commit, and the log entry | Checks pass before the commit |
