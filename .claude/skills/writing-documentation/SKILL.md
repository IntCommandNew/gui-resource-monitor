---
name: writing-documentation
description: Rules for documenting code in the gui-resource-monitor project according to PEP 257 and related PEPs. Use whenever writing or changing modules, classes, functions, docstrings, comments, or type hints here, even if the user does not mention a skill. For standalone Markdown files, use writing-documents.
---

# Writing code documentation

## Context

Last checked: 2026-12-27.

- **Why it matters:** the course requires the whole project to be documented according to PEP specifications. Without it, the project is not graded.
- **Phase:** phases 1 (collection), 2 (live window), 3 (storage), 4 (history), 5 (export), and 6 (refinement) are built and documented.
- **Standards:** PEP 257 (docstrings), PEP 8 (comments), PEP 484 (type hints).
- **Checked by:** Ruff's `D`, `ANN`, and `W505` rules, and Pyright in strict mode for the types, set in `pyproject.toml`.

## Rules

### Docstrings

1. Every package, module, class, public method, and function has one. Tests too: one line saying what behavior is checked.
2. Use triple double quotes. Start with a one-line summary that ends with a period.
3. Write function summaries as commands: "Return the latest sample.", not "Returns...".
4. If more is needed, leave a blank line after the summary, then explain. Put the closing quotes on their own line.
5. Describe what a caller needs: behavior, units, side effects, exceptions raised, and thread restrictions. Do not repeat the signature or describe the implementation.
6. Document a class's constructor in `__init__`, and its signals and public attributes in the class docstring.

```python
def average(samples: Sequence[Sample], start: float) -> float | None:
    """Return the mean CPU usage, in percent, since a given time.

    Args:
        samples: Samples ordered from oldest to newest.
        start: Beginning of the interval, in UTC epoch seconds.

    Returns:
        The mean, or None if no sample is in the interval.
    """
```

Use the `Args`, `Returns`, and `Raises` sections only when they add something the names and types do not already say.

### Comments

- Explain why, not what. If a comment explains what the code does, try to make the code clearer first.
- Write complete sentences and update them together with the code.
- Do not leave commented-out code or notes about past versions.

### Characters

The rule for keyboard characters in the `writing-code` skill applies to docstrings and comments too.

## Checks

```powershell
.\.venv\Scripts\python.exe -m ruff check --select D,ANN,W505 .
.\.venv\Scripts\python.exe .claude\skills\writing-code\scripts\check_ascii.py
```

Ruff only checks form. Compare each docstring you changed with what the code really does. Finish with the steps in `.claude/skills/MAINTENANCE.md`.
