---
name: reviewing-phase
description: Code review checklist for the gui-resource-monitor project. Use at the end of every project phase, before its commit, and whenever the user asks for a review of code here, even if the user does not mention a skill.
---

# Reviewing a phase

## Context

Last checked: 2026-12-27.

- **Phase:** phases 1 (collection), 2 (live display), 3 (storage), 4 (history), and 5 (export) are built and reviewed. Phase 6 (refinement) is next.
- **Course rules:** each phase is a separate, clearly named commit that works. All requirements must be met and the code documented according to PEP specifications, or the project is not graded.
- **Report:** `CODE_REVIEW_LOG.md` in the repository root. It is public on GitHub.
- **Linux tests:** GitHub runs them after each push (`.github/workflows/tests.yml`). Check the result after pushing.
- **Branch:** `main`, pushed to `origin` on GitHub when the user asks.
- **Architecture:** follow `ARCHITECTURE.md`, approved by the user: folder structure and data flow. Check the code against it.

## Steps

1. **Collect the changes.** Use `git status` and `git diff HEAD`, and include untracked files. Review the whole phase, not only the last edit.
2. **Check the requirements.** Go through every bullet and the "Functional Output" of the phase in `SPECIFICATIONS.md`. Name the code and the test that cover each one.
3. **Run the checks** from the `writing-code`, `writing-documents`, and `testing` skills.
4. **Run the app** and use what the phase added, including closing the app.
5. **Read the changes** as someone who did not write them, looking for the problems below.
6. **Confirm each finding** by running it or tracing the code. Drop the ones that turn out to be wrong.
7. **Write the report** in `CODE_REVIEW_LOG.md`, before fixing anything. List every confirmed finding as Open.
8. **Fix every finding**, including minor ones. Add a test for each bug. Ask the user before a fix that changes scope or design.
9. **Review the fixes** and rerun all checks. Add new problems to the same report. Repeat until no finding is open.
10. **Close the report:** fill in how each finding was fixed, and set the result. Then tell the user the outcome.

## What to look for

- **Correctness:** wrong units or rates, counters that reset, division by zero, time zones, daylight saving time, gaps in data, and limits of intervals.
- **Threads:** widgets used outside the main thread, SQLite connections shared between threads, and threads that keep running after closing.
- **Resources:** unlimited memory growth, unclosed connections or files, and blocking work in the main thread.
- **Errors:** hidden exceptions, and failures the user never hears about.
- **Simplicity:** unused code, duplicates, and layers or options that nothing needs.
- **Tests:** checks that would still pass if the code were broken.
- **Interface:** the checks in the `designing-ui` skill, if the phase changed it.
- **Documents:** README, docstrings, and `requirements.txt` match the code.
- **Repository:** no secrets, personal data, databases, exports, or temporary files.

## Report format

Add each review at the bottom of `CODE_REVIEW_LOG.md`:

```markdown
## Review 1: phase 1, resource data collection

- **Date:** 2026-01-31 14:05
- **Prompt:** 12
- **Reviewed:** what was included
- **Checks:** each check and its result
- **Not checked:** what was left out and why, or "Nothing"
- **Result:** Open, or Ready to commit

| ID | Severity | Where | Finding | Status | Fix |
| --- | --- | --- | --- | --- | --- |
| 1.1 | Major | `file.py:42` | What is wrong and what it causes | Fixed | What was changed, and the test |
```

- **Severity:** a blocker breaks a requirement, loses data, or crashes the app. A major finding gives wrong results or harms normal use. Everything else is minor.
- **Status:** Open, Fixed, or Accepted. Only the user can accept a finding without a fix; write down their reason.
- If there are no findings, still add the report and say so.
- Describe a leaked secret by kind and place only. Never copy it into the report.

## Before the commit

Do not commit while any finding is Open. Update the skills for the new phase, write the logs, and run the check for sensitive data from the `writing-documents` skill last. Only then commit, so that the commit contains the logs and the report. Commit and push only when the user asks. Finish with the steps in `.claude/skills/MAINTENANCE.md`.
