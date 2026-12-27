# Skill change log

One row for each change to a file in `.claude/skills`. Prompt numbers refer to `PROMPT_LOG.md`.

| Time | Prompt | Skill | Change | Reason |
| --- | --- | --- | --- | --- |
| 2026-12-26 15:49 | 8 | `writing-code` | Created, with the script `check_ascii.py` | Rules for code, including keyboard characters only |
| 2026-12-26 15:49 | 8 | `writing-documents` | Created | Rules and format checks for Markdown files |
| 2026-12-26 15:49 | 8 | `writing-documentation` | Created | Rules for docstrings and comments, based on the PEPs |
| 2026-12-26 15:49 | 8 | `testing` | Created | Tests are written from phase 1 |
| 2026-12-26 15:49 | 8 | `reviewing-phase` | Created | A code review follows every phase |
| 2026-12-26 15:49 | 8 | `designing-ui` | Created, with `references/sources.md` | UI and UX rules condensed from public design repositories |
| 2026-12-26 15:49 | 8 | All | Created `MAINTENANCE.md` | Shared rules for logging and for keeping the skills current |
| 2026-12-26 16:14 | 10 | `reviewing-phase` | Added the report in `CODE_REVIEW_LOG.md`; every finding must be fixed before the commit | Requested by the user |
| 2026-12-26 16:14 | 10 | `writing-documents` | Added rules for redacting sensitive data, with `check_sensitive.py` and its tests | The logs are public |
| 2026-12-26 16:14 | 10 | `testing` | Updated the context: first tests exist | Keep the context current |
| 2026-12-26 16:14 | 10 | All | Added the redaction rule to `MAINTENANCE.md` | The skill logs are public too |
| 2026-12-26 16:32 | 13 | `writing-documents` | Added `DECISION_LOG.md` to the context, with rules for its entries | Requested by the user |
| 2026-12-26 16:32 | 13 | All | Added a reminder in `MAINTENANCE.md` to record major decisions | Requested by the user |
| 2026-12-26 16:40 | 14 | `writing-documents` | Added `.markdownlint.json` to the context | The VS Code extension does not read `pyproject.toml` |
| 2026-12-26 16:46 | 16 | `writing-code` | Pointed the context to the draft architecture | Keep the context current |
| 2026-12-26 16:46 | 16 | `testing` | Added the proposed test folder and package name | Keep the context current |
| 2026-12-26 16:46 | 16 | `reviewing-phase` | Pointed the context to the draft architecture | Keep the context current |
| 2026-12-26 16:46 | 16 | `writing-documents` | Added `ARCHITECTURE.md` and the new README content to the context | Keep the context current |
| 2026-12-26 17:09 | 17 | `writing-code` | Marked the architecture as approved in the context | The user approved the plan |
| 2026-12-26 17:09 | 17 | `testing` | Marked the architecture as approved in the context | The user approved the plan |
| 2026-12-26 17:09 | 17 | `reviewing-phase` | Marked the architecture as approved in the context | The user approved the plan |
| 2026-12-26 17:09 | 17 | `writing-documents` | Marked the architecture as approved in the context | The user approved the plan |
| 2026-12-26 17:19 | 18 | `writing-code` | Added how processes are read, and removed the open question about metrics | The plan changed |
| 2026-12-26 17:19 | 18 | `testing` | Added the Windows process call to the values that tests replace | The plan changed |
| 2026-12-26 17:19 | 18 | `designing-ui` | Added the details and the top programs to the live screen | The plan changed |
| 2026-12-26 17:35 | 20 | `writing-documents` | Added `HANDOFF.md` to the context | New document |
| 2026-12-26 17:39 | 21 | `writing-documents` | Removed `HANDOFF.md` from the context, and added that handoffs stay in local memory | Requested by the user |
| 2026-12-26 17:49 | 22 | `writing-code` | Updated the phase, and added the packages, the thread rule for `Collector`, and the exception for `print` | Phase 1 was built |
| 2026-12-26 17:49 | 22 | `writing-documentation` | Updated the phase | Phase 1 was built |
| 2026-12-26 17:49 | 22 | `testing` | Updated the phase, and added the settings and what is not covered on purpose | Phase 1 was built |
| 2026-12-26 17:49 | 22 | `reviewing-phase` | Updated the phase | Phase 1 was built |
| 2026-12-26 17:49 | 22 | `designing-ui` | Updated the phase | Phase 1 was built |
| 2026-12-26 17:49 | 22 | `writing-documents` | Updated the phase and the description of the README | Phase 1 was built |
| 2026-12-26 18:07 | 23 | `testing` | Added the Linux tests on GitHub | Requested by the user |
| 2026-12-26 18:07 | 23 | `reviewing-phase` | Added the Linux tests on GitHub | Requested by the user |
| 2026-12-26 18:33 | 24 | `testing` | Added the new test names, the structure of a test, and an example | Requested by the user |
| 2026-12-26 18:33 | 24 | `writing-code` | Added Pyright in strict mode, and a missing type in `check_ascii.py` | Requested by the user |
| 2026-12-26 18:33 | 24 | `writing-documentation` | Added Pyright to the checks | Requested by the user |
| 2026-12-26 18:33 | 24 | `writing-documents` | Restructured the tests of `check_sensitive.py` | Requested by the user |
| 2026-12-26 19:17 | 26 | `testing` | Noted that the tests pass on Linux | First run on GitHub |
| 2026-12-26 19:26 | 29 | `designing-ui` | Noted that a design proposal waits for approval | Phase 2 started |
| 2026-12-26 19:38 | 30 | `designing-ui` | Noted the theme button and the two proposed looks | Requested by the user |
| 2026-12-26 19:59 | 31 | `designing-ui` | Described the chosen look, the tools, and `DESIGN.md` | Phase 2 was built |
| 2026-12-26 19:59 | 31 | `reviewing-phase` | Updated the phase | Phase 2 was built |
| 2026-12-26 19:59 | 31 | `testing` | Updated the phase, and added the Qt test setup and `QTest` | Phase 2 was built |
| 2026-12-26 19:59 | 31 | `writing-code` | Updated the phase and the packages | Phase 2 was built |
| 2026-12-26 19:59 | 31 | `writing-documentation` | Updated the phase | Phase 2 was built |
| 2026-12-26 19:59 | 31 | `writing-documents` | Updated the phase, and added `DESIGN.md` | Phase 2 was built |
| 2026-12-26 20:22 | 32 | `designing-ui` | Added a note about thin lines and display scaling | A border was sometimes incomplete |
| 2026-12-26 21:00 | 33 | `testing` | Noted that the tests of phase 2 pass on Linux | First run on GitHub |
| 2026-12-26 21:12 | 34 | `writing-code` | Updated the phase, and described the storage | Phase 3 was built |
| 2026-12-26 21:12 | 34 | `testing` | Updated the phase, and added how to test locks and protect the user's history | Phase 3 was built |
| 2026-12-26 21:12 | 34 | `writing-documentation` | Updated the phase | Phase 3 was built |
| 2026-12-26 21:12 | 34 | `writing-documents` | Updated the phase | Phase 3 was built |
| 2026-12-26 21:12 | 34 | `designing-ui` | Updated the phase | Phase 3 was built |
| 2026-12-26 21:12 | 34 | `reviewing-phase` | Updated the phase | Phase 3 was built |
| 2026-12-26 22:07 | 35 | `testing` | Noted that the tests of phase 3 pass on Linux | First run on GitHub |
| 2026-12-26 22:37 | 36 | `designing-ui` | Updated the phase, and added the navigation and the layout of the history | Phase 4 was built |
| 2026-12-26 22:37 | 36 | `writing-code` | Updated the phase, and added notes about PyQtGraph and signals | Phase 4 was built, and two of these points caused errors |
| 2026-12-26 22:37 | 36 | `testing` | Updated the phase, and added how to test the mouse on a history graph | Phase 4 was built |
| 2026-12-26 22:37 | 36 | `writing-documentation` | Updated the phase | Phase 4 was built |
| 2026-12-26 22:37 | 36 | `writing-documents` | Updated the phase | Phase 4 was built |
| 2026-12-26 22:37 | 36 | `reviewing-phase` | Updated the phase | Phase 4 was built |
| 2026-12-26 23:28 | 37 | `designing-ui` | Added what the user prefers for unusable controls and the focus | Feedback of the user on phase 4 |
| 2026-12-27 00:42 | 39 | `writing-code` | Added how to write defaults in `typings` | Pylance reported errors that Pyright does not |
| 2026-12-27 00:50 | 40 | `testing` | Noted that the tests of phase 4 pass on Linux | First run on GitHub |
| 2026-12-27 01:08 | 41 | `writing-code` | Updated the phase and how the export works | Phase 5 was built |
| 2026-12-27 01:08 | 41 | `designing-ui` | Updated the phase, and replaced the undecided export with the decision | The user chose the design of the export |
| 2026-12-27 01:08 | 41 | `testing` | Updated the phase, and added how to test the save dialog | Phase 5 was built |
| 2026-12-27 01:08 | 41 | `writing-documentation` | Updated the phase | Phase 5 was built |
| 2026-12-27 01:08 | 41 | `writing-documents` | Updated the phase | Phase 5 was built |
| 2026-12-27 01:08 | 41 | `reviewing-phase` | Updated the phase | Phase 5 was built |
| 2026-12-27 01:42 | 43 | `testing` | Noted that the tests of phase 5 pass on Linux | First run on GitHub |
| 2026-12-27 12:13 | 44 | `writing-code` | Updated the phase, and added the hourly summaries, the NumPy setting, and `prepareForPaint` | Phase 6 was built |
| 2026-12-27 12:13 | 44 | `designing-ui` | Updated the phase, and added the narrow layout | Phase 6 was built |
| 2026-12-27 12:13 | 44 | `testing` | Updated the phase and the coverage, and added how to run the tests in parallel and compare speed | Phase 6 was built |
| 2026-12-27 12:13 | 44 | `writing-documentation` | Updated the phase | Phase 6 was built |
| 2026-12-27 12:13 | 44 | `writing-documents` | Updated the phase | Phase 6 was built |
| 2026-12-27 12:13 | 44 | `reviewing-phase` | Updated the phase | Phase 6 was built |
| 2026-12-27 13:21 | 48 | `testing` | Noted that the tests of phase 6 pass on Linux | First run on GitHub |
| 2026-12-27 13:38 | 49 | `writing-code` | Described how the limits of intervals are read, and the export thread | Findings 6.8 and 6.10 |
| 2026-12-27 13:38 | 49 | `testing` | Added the tests of the whole app, and waiting for exports | Findings 6.9 and 6.10 |
| 2026-12-27 13:38 | 49 | `designing-ui` | Noted where the used disk space is shown | Finding 6.7 |
| 2026-12-27 14:14 | 50 | `writing-code` | Described how files are drawn now | Decisions 45 and 46 |
| 2026-12-27 14:14 | 50 | `designing-ui` | Described the tabs, and what an export contains | Decisions 45 to 47 |
| 2026-12-27 14:14 | 50 | `testing` | Added how to look at a PDF, and what has not run on Linux | Prompt 50 |
| 2026-12-27 15:25 | 53 | `testing` | Noted that the tests pass on Linux after prompt 50 | Run on GitHub |
| 2026-12-27 15:30 | 54 | `designing-ui` | Corrected what PyQtGraph is used for, and when to read the sources again | Review of the documents |
| 2026-12-27 15:30 | 54 | `writing-code` | Corrected what PyQtGraph is used for | Review of the documents |
| 2026-12-27 15:30 | 54 | `writing-documents` | Added the use of AI to the content of the README | Review of the documents |
