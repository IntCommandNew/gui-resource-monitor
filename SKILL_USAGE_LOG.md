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
