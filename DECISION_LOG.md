# Decision log

The major decisions in this project and the reasons for them, for anyone who wants to know why it is built this way. Prompt numbers refer to `PROMPT_LOG.md`.

Add new decisions at the bottom. When a decision changes, keep the old entry, set its status to "Replaced by" with the new number, and add a new entry. The status is Accepted, Postponed, or Replaced.

## 1. Collect metrics with psutil

- **Date:** 2026-12-26 (prompt 4)
- **Status:** Accepted
- **Decision:** Use `psutil` for CPU, memory, disk, and network usage.
- **Why:** One library covers all four metrics and works on several operating systems.
- **Alternatives:** None were compared.

## 2. Build the interface with PySide6 and PyQtGraph

- **Date:** 2026-12-26 (prompts 4, 5)
- **Status:** Accepted
- **Decision:** Use PySide6 widgets (the smaller `PySide6-Essentials` package) and PyQtGraph for the graphs.
- **Why:** The user wanted a more modern look. In a test on the development computer, updating a live graph took about 5 ms, and drawing a week of one-second samples took about 36 ms.
- **Alternatives:** tkinter with matplotlib was recommended first, because it is simpler and has fewer dependencies. A web interface (Streamlit or Flask) fits a desktop project less well.

## 3. Collect data in a background thread

- **Date:** 2026-12-26 (prompts 4, 5)
- **Status:** Accepted
- **Decision:** Collect data in a `QThread` and send it to the interface through signals.
- **Why:** The specifications require graphs that update without freezing the interface. Signals are Qt's own safe way to pass data between threads.
- **Alternatives:** Python's `threading` with a queue, which was planned for tkinter.

## 4. Store history in SQLite

- **Date:** 2026-12-26 (prompt 4)
- **Status:** Accepted
- **Decision:** Use Python's built-in `sqlite3`, without an extra database layer.
- **Why:** It needs no server or installation, keeps everything in one file, and finds time intervals quickly with an index.
- **Alternatives:** SQLAlchemy is too much for one or two tables. pandas is not needed, because SQL can filter and average the data.

## 5. Export graphs as high-resolution images

- **Date:** 2026-12-26 (prompt 5)
- **Status:** Accepted
- **Decision:** Draw the graph to a large image, then save it as JPEG or place it in a PDF.
- **Why:** In a test, drawing the graph straight into a PDF misplaced the legend and axes. Placing an image in the PDF worked. The drawback is that text in the PDF cannot be selected.
- **Alternatives:** Drawing directly into the PDF.

## 6. Check the project with pytest, Ruff, and PyMarkdown

- **Date:** 2026-12-26 (prompts 4, 5, 8)
- **Status:** Accepted
- **Decision:** Use pytest with pytest-qt and pytest-cov for tests, Ruff for code and docstrings, and PyMarkdown for documents.
- **Why:** Ruff checks both PEP 8 and PEP 257, which the course's documentation requirement calls for. pytest-qt can test Qt windows, and pytest-cov shows what is not tested.
- **Alternatives:** None were compared.

## 7. Develop on Python 3.14 and stay compatible with 3.13

- **Date:** 2026-12-26 (prompts 6, 7)
- **Status:** Accepted
- **Decision:** Use Python 3.14 in the project's virtual environment, installed next to 3.13. Do not use features that only 3.14 has.
- **Why:** Python 3.13 now gets only security fixes, and switching was easiest before any code existed. Staying compatible lets the project run on a computer that still has 3.13.
- **Alternatives:** Python 3.15 was less than three months old. Staying on 3.13 would also have worked.

## 8. Log every prompt

- **Date:** 2026-12-26 (prompts 1, 2)
- **Status:** Accepted
- **Decision:** Record each prompt, its time, and a summary in `PROMPT_LOG.md`, before any commit it leads to.
- **Why:** The user wants every prompt to be on GitHub.
- **Alternatives:** None were discussed.

## 9. Write our own project skills

- **Date:** 2026-12-26 (prompt 8)
- **Status:** Accepted
- **Decision:** Keep six skills in `.claude/skills`, each with the current project context, and update them when the context changes.
- **Why:** The user does not want to explain the context again at every use. The public design skills are made for websites, and some run their own scripts, so their advice was condensed instead.
- **Alternatives:** Installing the public design skills.

## 10. Test and review in every phase

- **Date:** 2026-12-26 (prompts 8, 10)
- **Status:** Accepted
- **Decision:** Write tests from phase 1, and review the code after every phase. Record each review in `CODE_REVIEW_LOG.md` and fix every finding before the commit.
- **Why:** The user asked for it, so that problems are fixed before the code is committed. It also supports the course rule that every phase must work.
- **Alternatives:** Leaving tests to phase 6, where the specifications list them.

## 11. Use only keyboard characters in code files

- **Date:** 2026-12-26 (prompt 8)
- **Status:** Accepted
- **Decision:** Write any other character as an escape code. `check_ascii.py` checks this.
- **Why:** The user finds it more elegant than pasting Unicode characters from the web that are not on the keyboard.
- **Alternatives:** None were discussed.

## 12. Redact sensitive data

- **Date:** 2026-12-26 (prompt 10)
- **Status:** Accepted
- **Decision:** Replace secrets and personal data with a label in every file, including quoted prompts, and check before every commit.
- **Why:** The files go to GitHub, and pushed data is hard to remove completely.
- **Alternatives:** None were discussed.

## 13. Use the private GitHub email for commits

- **Date:** 2026-12-26 (prompts 10, 11)
- **Status:** Accepted
- **Decision:** Use the private address in this repository. The one commit with the personal address was rewritten and force-pushed.
- **Why:** Git stores the author's email in every commit. Rewriting carried little risk while there were only two commits.
- **Alternatives:** Changing only future commits, which would have left the address in the history.

## 14. Leave commits unsigned for now

- **Date:** 2026-12-26 (prompts 12, 13)
- **Status:** Postponed
- **Decision:** Do not set up commit signing yet, so commits made on this computer are not marked as Verified on GitHub.
- **Why:** The user has not set up signing on any other project yet, and the course does not require it. It does not affect how commits work.
- **Alternatives:** Signing with an SSH key, which was recommended and can still be added later.
