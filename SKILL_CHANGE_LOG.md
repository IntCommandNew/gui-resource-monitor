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
