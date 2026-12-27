---
name: writing-documents
description: Rules for standalone documents in the gui-resource-monitor project. Use whenever creating or editing a Markdown file or other document here, such as the README, plans, specifications, design notes, or logs, even if the user does not mention a skill. For docstrings and comments inside code, use writing-documentation.
---

# Writing documents

## Context

Last checked: 2026-12-27.

- **Readers:** the user, a computer science student, and the teaching assistant who grades the project on GitHub.
- **Phase:** phases 1 (collection), 2 (live window), 3 (storage), 4 (history), 5 (export), and 6 (refinement) are built.
- **Documents:** `README.md` (purpose, status, how to install, run, and test, and how AI was used), `SPECIFICATIONS.md` (from the course pages), `ARCHITECTURE.md` (approved plan), `DESIGN.md` (look and behavior of the interface), `PROMPT_LOG.md`, `SKILL_USAGE_LOG.md`, `SKILL_CHANGE_LOG.md`, `CODE_REVIEW_LOG.md`, `DECISION_LOG.md`.
- **Handoffs between sessions:** kept in Claude's local memory, never in the repository.
- **Visibility:** everything in the repository is public on GitHub.
- **Format:** Markdown, displayed by GitHub. Rules are under `[tool.pymarkdown]` in `pyproject.toml`. The markdownlint extension in VS Code reads the same rules from `.markdownlint.json`, so change both files together.

## Rules

1. Decide who will read the document and what they need to do with it. Put that first.
2. Use plain, specific sentences and only as much length as the reader needs.
3. State only what is true now. Check commands, paths, versions, and numbers before writing them down.
4. Use one `#` title, do not skip heading levels, and use sentence case in headings.
5. Use numbered lists for steps, bullets for sets, and tables for comparing several properties.
6. Give code blocks a language. Put file names, commands, and identifiers in backticks.
7. Use relative links for files in the repository.
8. Prefer plain punctuation. Accented letters are fine where a name or quotation needs them.

### Special cases

- **Logs:** add new entries at the bottom and copy prompts word for word, including mistakes, except for sensitive data. Do not rewrite old entries, except to correct a factual error.
- **`DECISION_LOG.md`:** add an entry in the same prompt in which a major decision is made, changed, or postponed. A decision is major if it affects the technology, structure, data, design, or way of working, or is hard to undo. Give the real reason and the alternatives. If no reason was given, say so instead of inventing one.
- **`SPECIFICATIONS.md`:** keep the course's wording. Do not add our own decisions to it.
- **README:** a new reader must be able to install, run, and test the app from it alone. Update it whenever one of those steps changes.

### Sensitive data

Redact it before writing it to a file, in every log and document, including quoted prompts, pasted text, command output, and descriptions of attachments.

- **Always redact:** passwords, tokens, keys, email addresses, phone numbers, postal addresses, identity numbers, account names, computer names, IP addresses, folders that contain a user name, and private data about other people.
- **How:** replace only the sensitive part with its kind, for example `[REDACTED: email address]`. Never write part of the value.
- **Allowed:** the author's name and group in `README.md`, which the user published.
- **When unsure:** redact, and tell the user.
- **If something was already pushed:** tell the user at once. Editing the file does not remove it from the Git history, and an exposed secret must be replaced.

## Checks

Run this from the repository root and fix what it reports:

```powershell
.\.venv\Scripts\python.exe -m pymarkdown scan -r --respect-gitignore .
.\.venv\Scripts\python.exe .claude\skills\writing-documents\scripts\check_sensitive.py
```

The second command finds common kinds of sensitive data, not all of them, so also read what you wrote with this in mind. Run it again right before every commit.

Never change a quoted prompt to satisfy a check. Then reread the document once as its reader, and check that every link and path exists. Finish with the steps in `.claude/skills/MAINTENANCE.md`.
