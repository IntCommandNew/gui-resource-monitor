# Skill maintenance

These rules apply to every skill in this folder.

## When a skill is used

1. Load the skill as soon as the work matches its description. The user does not have to ask for it.
2. Compare its Context section with the repository. If something is out of date, fix the skill first.
3. Add a row to `SKILL_USAGE_LOG.md` in the repository root. Log each skill once per prompt.

## When the context changes

Update every affected skill in the same prompt as the change, and before the commit if there is one.

| What changed | Skills to update |
| --- | --- |
| A phase starts or ends | All |
| Python version, package, or environment | `writing-code`, `testing`, and `designing-ui` if it affects the GUI |
| Folder structure, modules, or data flow | `writing-code`, `writing-documentation`, `testing`, `reviewing-phase` |
| Check command or tool setting | Every skill that runs it |
| Document added, renamed, or removed | `writing-documents` |
| Design decision, screen, or theme | `designing-ui` |
| New standing rule from the user | Every skill it applies to |

If the change comes from a major decision, also record it in `DECISION_LOG.md`, as described in the `writing-documents` skill.

Keep the Context sections short and factual: current state only, no history. Leave out anything undecided, or mark it as undecided.

## When a skill is changed

Add a row to `SKILL_CHANGE_LOG.md` in the repository root for every change to a file in this folder, including creating or deleting one.

The logs are public. Redact sensitive data as described in the `writing-documents` skill.

Both logs use local time and the prompt number from `PROMPT_LOG.md`. New rows go at the bottom.
