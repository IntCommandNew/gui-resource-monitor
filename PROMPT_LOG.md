# Prompt Log

Each entry records the prompt as written, any attachments, and a summary of what was done. Attached text is included as it is; other attachments are described.

Times are local. The execution time runs from when the prompt was sent to when the work was finished. The entry is written before the commit (if there is one), so from prompt 2 onwards it is measured up to the moment the entry is written and leaves out the commit itself and the closing reply.

## Prompt 1

- **Sent:** 2026-12-26 14:10
- **Execution time:** 30 s

### Prompt

> in this folder we will build a python project. I already created a GitHub repo and this is the cloned repo where we will build our project. to get started, pull the project's specifications from https://gdt050579.github.io/python-course-fii/projects_a/15.html and put them in a md file. more information can be found at https://gdt050579.github.io/python-course-fii/projects.html . after you get the specifications and read them, wait for my next prompt. regarding prompts, start with this prompt a prompt log file. record both my prompt an a summary of what was done based on the prompt. if I attach a text, put the text in the prompt log file as it is. if I attach something else, specify what I attached with a description. don't save the attached items as files unless specified.

### Attachments

None.

### Summary

- Downloaded and read the project page and the general project rules page.
- Created `SPECIFICATIONS.md` with the six project phases and the rules that apply to a type A project (grading, glossary, final observations).
- Created this prompt log, `PROMPT_LOG.md`.
- No code was written and nothing was committed.

## Prompt 2

- **Sent:** 2026-12-26 14:24
- **Execution time:** 14 s

### Prompt

> for the prompt log file, when a prompt results in a commit, log the prompt before the commit so that all prompts can be logged and put on GitHub. also, if possible, log the hour and minute when the prompt was sent and the time it took for the work to be executed.

### Attachments

None.

### Summary

- Added the sent time and execution time to the log format, and filled them in for prompt 1 from the session transcript.
- Set the rule that a prompt's entry is written before its commit, so the commit includes it.
- Nothing was committed.

## Prompt 3

- **Sent:** 2026-12-26 14:26
- **Execution time:** 7 s

### Prompt

> commit and push the specifications and prompt log

### Attachments

None.

### Summary

- Committed `SPECIFICATIONS.md` and `PROMPT_LOG.md` (including this entry) to `main` and pushed to GitHub.
