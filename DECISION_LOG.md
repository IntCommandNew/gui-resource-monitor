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
- **Why:** The user wants every prompt to be on GitHub. In prompt 52, the user explained that the entire process is documented for transparency.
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

## 15. Keep Qt out of collection and storage

- **Date:** 2026-12-26 (prompts 16, 17)
- **Status:** Accepted
- **Decision:** Only the threads, the export, and the interface use Qt. The collector, the recent history, and the storage are plain Python.
- **Why:** These parts can be tested without a window.
- **Alternatives:** None were compared.

## 16. Read history in a second background thread

- **Date:** 2026-12-26 (prompts 16, 17)
- **Status:** Accepted
- **Decision:** One thread takes and saves samples, and another reads history. Each has its own database connection.
- **Why:** Summarizing a long interval took up to 4.7 s in a test. In the main thread it would freeze the window, and in the sampling thread it would delay samples.
- **Alternatives:** None were compared.

## 17. Keep per-minute summaries next to the samples

- **Date:** 2026-12-26 (prompts 16, 17)
- **Status:** Accepted
- **Decision:** Save every sample for 30 days, and one row per minute in `minute_summaries` for 1 year. Use the summaries for intervals longer than one day.
- **Why:** Reading 30 days from the samples took 4.7 s, too slow for zooming, and the summaries have 60 times fewer rows. The minimum and maximum keep short peaks visible. The user found the first name, `minutes`, too vague.
- **Alternatives:** Reading everything from the samples, which is simpler but slow.

## 18. Record only while the window is open

- **Date:** 2026-12-26 (prompts 16, 17)
- **Status:** Accepted
- **Decision:** Closing the window stops recording.
- **Why:** The specifications do not ask for more, and recording in the background would be extra work.
- **Alternatives:** Recording from the notification area.

## 19. Filter history by metric and interval

- **Date:** 2026-12-26 (prompts 16, 17)
- **Status:** Accepted
- **Decision:** The user chooses which metrics and which interval to show.
- **Why:** The specifications ask for filtering but do not say what to filter.
- **Alternatives:** None were compared.

## 20. Monitor more than the required metrics

- **Date:** 2026-12-26 (prompts 17, 18)
- **Status:** Accepted
- **Decision:** Add the load of each core, memory, page file, and disk sizes, network totals, battery, uptime, and the top programs. Save only the page file use and the battery level to the history.
- **Why:** They are useful in everyday monitoring and almost free to read. Saving only two of them keeps the database small.
- **Alternatives:** GPU load is left for after phase 6, because psutil cannot read it. CPU frequency never changed in a test, and psutil cannot read temperatures or fan speeds on Windows.

## 21. Include the top programs from phase 1

- **Date:** 2026-12-26 (prompt 18)
- **Status:** Accepted
- **Decision:** Collect the top programs in phase 1 and show them in phase 2, live only. Add up processes with the same name.
- **Why:** The user wants them from the start and did not say why. They show what is slowing the computer down.
- **Alternatives:** Adding them after the live window works, which was recommended first.

## 22. Read processes with a direct Windows call

- **Date:** 2026-12-26 (prompt 18)
- **Status:** Accepted
- **Decision:** On Windows, read all processes with `NtQuerySystemInformation` through `ctypes`. Use psutil on other systems.
- **Why:** In a test, psutil needed 1.8 s and a full CPU core for 290 processes, and the direct call needed 7 ms for the same values. A monitor should not slow down the computer. It is also fast enough for the sampling thread, so no third thread is needed. The source code of psutil 7.2.2 shows that the slow path exists only on Windows, so other systems do not need a replacement (prompt 19).
- **Alternatives:** psutil in a separate, slower thread, or leaving out protected system processes. The drawback of the direct call is that Microsoft may change it, so the app must continue without the list if it fails.

## 23. Pin exact package versions

- **Date:** 2026-12-26 (prompt 22)
- **Status:** Accepted
- **Decision:** List exact versions in `requirements.txt` and `requirements-dev.txt`, and add each package in the phase that first uses it.
- **Why:** Anyone who installs the project, such as the teaching assistant, gets the versions it was tested with.
- **Alternatives:** Version ranges, which bring updates automatically but can break the app without a change in the project.

## 24. Run the tests on Linux on GitHub

- **Date:** 2026-12-26 (prompts 22, 23)
- **Status:** Accepted
- **Decision:** GitHub runs the tests on Linux at every push and pull request, with Python 3.13 and 3.14.
- **Why:** The app is developed on Windows, and processes are read differently on other systems. The run also shows how fast psutil reads processes on Linux, which had not been measured.
- **Alternatives:** Testing only on the development computer.

## 25. Check types with Pyright in strict mode

- **Date:** 2026-12-26 (prompt 24)
- **Status:** Accepted
- **Decision:** All code must pass Pyright in strict mode. The setting is in `pyproject.toml`.
- **Why:** The user turned strict mode on in VS Code and wanted to keep it if every error could be resolved, which was possible without silencing any. VS Code uses the same checker, so both show the same errors.
- **Alternatives:** A more permissive mode.

## 26. Name tests with given, when, and then

- **Date:** 2026-12-26 (prompt 24)
- **Status:** Accepted
- **Decision:** Name tests `test_given_<state>_when_<action>_then_<expected>`, in one class for each class or function under test. Each test checks one behavior, has separate arrange, act, and assert parts, contains no `if` or loop, and uses fakes written by hand.
- **Why:** The user wants to follow the conventions of another course's .NET assignment. The names are in lowercase, because PEP 8 asks for it and the course requires PEP rules.
- **Alternatives:** The exact .NET form, `Given_<state>_When_<action>_Then_<expected>`, which breaks PEP 8. The assignment's other rules, about CQRS, databases, and web requests, do not apply here.

## 27. Make the repository public

- **Date:** 2026-12-26 (prompt 26)
- **Status:** Accepted
- **Decision:** The repository on GitHub is public. It was private before, although the project's notes already described it as public.
- **Why:** GitHub refused to run the Linux tests because of the account's billing or spending limit, and its standard computers are free for public repositories. The tests ran after the change. The files in the current Git history were checked for sensitive data, and nothing was found.
- **Alternatives:** Solving the billing problem, or running the tests in Docker on the development computer.

## 28. Add a button that switches the theme

- **Date:** 2026-12-26 (prompt 30)
- **Status:** Accepted
- **Decision:** The window has a button that switches between a dark and a light theme.
- **Why:** The user asked for it and did not say why.
- **Alternatives:** Only following the system's theme, which was proposed first.

## 29. Give the window the look of a terminal monitor

- **Date:** 2026-12-26 (prompts 30, 31)
- **Status:** Accepted
- **Decision:** The window looks like monitors that run in a terminal, mainly btop: a font with equal character widths, boxes with titles in the border, graphs made of dots, and meters made of segments. `DESIGN.md` describes it.
- **Why:** The user asked for a look inspired by such programs and chose it after comparing mockups. It also shows more at once, such as the load of each core as a number.
- **Alternatives:** A more common modern look with smooth line graphs, which reads exact curves better.

## 30. Draw the live graphs without PyQtGraph

- **Date:** 2026-12-26 (prompt 31)
- **Status:** Accepted
- **Decision:** The live graphs are drawn directly with Qt. PyQtGraph is added in phase 4, for the history and the export. This limits decision 2 to those graphs.
- **Why:** PyQtGraph draws lines, not a grid of dots. Preparing and drawing the whole window took about 25 ms at 1920 by 1080 pixels, once per second.
- **Alternatives:** Changing how PyQtGraph draws, or PyQtGraph's lines in a window that otherwise looks like a terminal.

## 31. Update the minute summary and delete old rows with every sample

- **Date:** 2026-12-26 (prompt 34)
- **Status:** Accepted
- **Decision:** Saving a sample also recalculates the summary of its minute and deletes at most 1,000 old rows from each table, all in one transaction.
- **Why:** The summaries are always right, also after a crash, a restart, or a change of the clock, without any code for these cases. Saving still takes only about 0.14 ms. Small deletions never delay a sample, even after a month without the app, and limit the loss if the clock is wrong for a short time.
- **Alternatives:** Summarizing each minute when it ends and cleaning up once an hour. That writes less, but needs extra steps after a crash, and can block the sampling for seconds.

## 32. Report a damaged database, but never replace it

- **Date:** 2026-12-26 (prompt 34)
- **Status:** Accepted
- **Decision:** If the database cannot be used, the window says why and the app tries again with every sample. The file stays as it is, and the README explains how to start a new one.
- **Why:** The file may hold a year of history that can still be repaired, and a locked file or a full disk usually recovers without help.
- **Alternatives:** Renaming the damaged file and starting a new one automatically, which saves the user a step but can hide that the history is gone.

## 33. Show the history as graphs below each other, on its own tab

- **Date:** 2026-12-26 (prompt 36)
- **Status:** Accepted
- **Decision:** The header has two tabs, Live and History. The history has one wide graph for each metric, below each other on the same time axis, with the statistics next to each graph.
- **Why:** The user chose both after comparing sketches. The assistant recommended them because the graphs show what else happened when something was slow, and the tabs always show where the user is.
- **Alternatives:** One large graph for one metric at a time, or a grid of two by two graphs. For the navigation, one button that switches the page, or a separate window.

## 34. Read the visible interval again after every zoom

- **Date:** 2026-12-26 (prompt 36)
- **Status:** Accepted
- **Decision:** After each zoom or movement, the visible interval is read from the database again, as at most about 1,000 points. A new request ends the reading of an older one.
- **Why:** Zooming in shows more detail, and the statistics always describe exactly what is visible. Ending old requests matters because reading a year takes about 3 s, which would delay the next answer and the closing of the window.
- **Alternatives:** Loading all samples once and zooming in memory, which needs far more memory and time, or stretching the points that were already read, which shows no more detail.

## 35. Describe the types of PyQtGraph in the project

- **Date:** 2026-12-26 (prompt 36)
- **Status:** Accepted
- **Decision:** `typings/pyqtgraph` lists the types of the few parts of PyQtGraph that the app uses.
- **Why:** PyQtGraph has no types, and decision 25 requires that all code passes Pyright in strict mode without silencing it.
- **Alternatives:** Silencing the errors in the files that use PyQtGraph, which would also hide real mistakes there.

## 36. Show the exact time at the line, and mark the point with the value

- **Date:** 2026-12-26 (prompt 37)
- **Status:** Accepted
- **Decision:** On the History page, the time next to the marking line is exactly that of the line. The values are those of the nearest point, which is marked with a dot.
- **Why:** The user noticed that the time changed only some pixels after the mark on the axis, because it was the time of the last sample. The line in the graph is continuous, but the samples are not, and the dot shows this.
- **Alternatives:** Letting the marking line jump from point to point, which moves unevenly under the mouse and still does not fit the marks, because samples are not taken at whole seconds. Calculating values between two points, which would show values that were never measured.

## 37. Export the open page with one button in the header

- **Date:** 2026-12-27 (prompt 41)
- **Status:** Accepted
- **Decision:** One Export button in the header saves the graphs of the page that is open. The save dialog offers PDF and JPEG.
- **Why:** The user chose it after comparing sketches. The assistant recommended it because the button has the same place and key on both pages.
- **Alternatives:** A button on each page, at a different place on each, or a button on each graph, which needs four files for a full report.

## 38. Export one light page with all graphs

- **Date:** 2026-12-27 (prompt 41)
- **Status:** Accepted
- **Decision:** A file has one landscape A4 page with all visible graphs on the same time axis, with their legends and statistics. It is always light, on white.
- **Why:** The user chose both after comparing sketches. The assistant recommended them because one page shows what happened at the same time, JPEG has no pages, and light pages are readable on paper and save ink.
- **Alternatives:** One page or JPEG file per graph, with more detail. The theme of the window, which would print dark pages.

## 39. Build the exported page from the widgets of the history

- **Date:** 2026-12-27 (prompt 41)
- **Status:** Replaced by decisions 45 and 46
- **Decision:** The page is made of the graphs and tables of the History page, is never shown, and is drawn as an image with 300 dots per inch. The PDF contains this image. Live samples are exported in the same way, with lines instead of dots.
- **Why:** The file shows the same values and scales as the window without a second way to draw graphs. Tests before phase 1 had shown that graphs drawn straight into a PDF misplace the legend and the axes.
- **Alternatives:** Drawing straight into the PDF, which would keep the text selectable. A separate drawing with another library, which would need another package.

## 40. Add a summary of each hour

- **Date:** 2026-12-27 (prompt 44)
- **Status:** Accepted
- **Decision:** A third table keeps a summary of each hour for a year. Intervals of more than 60 days are read from it. The app adds it to existing databases by itself.
- **Why:** Reading a year took 2.7 s, much longer than anything else in the app, and now takes 75 ms. Saving a sample still takes less than 0.3 ms, and the file grows by only a few megabytes. The limit of 60 days keeps at least about 700 points in a graph.
- **Alternatives:** Keeping only the minutes and showing "Loading...", as before. Summaries of days, which are too coarse for a few months.

## 41. Stack the panels of the Live page in narrow windows

- **Date:** 2026-12-27 (prompt 44)
- **Status:** Accepted
- **Decision:** If the graphs of memory, disk, and network do not fit next to each other, they are below each other. The smallest window is 760 pixels wide instead of 640.
- **Why:** Below about 1,000 pixels, the page had to be scrolled sideways, and part of the header and the network graph were not visible. Scrolling down is easier, for example with the mouse wheel.
- **Alternatives:** A smallest window of 1,000 pixels, which does not fit next to another window on many screens. Smaller graphs, which would cut the values.

## 42. Read the limits of long intervals from finer tables

- **Date:** 2026-12-27 (prompt 49)
- **Status:** Accepted
- **Decision:** The incomplete hours at both limits of an interval are read from the minutes, and the incomplete minutes from the samples. If a limit is older than 30 days, its whole minute counts.
- **Why:** The course asks for accurate history in any interval, but the statistics could include values from up to an hour outside of it. Only a few rows more are read, so a year still takes about 70 ms.
- **Alternatives:** Moving the shown interval to whole hours, which would change what the user chose. Keeping all samples for a year, which would need about 2.7 GB.

## 43. Show the used disk space as a column of the statistics

- **Date:** 2026-12-27 (prompt 49)
- **Status:** Accepted
- **Decision:** The Disk table of the History page and of exported files has a third column with the used space. The graph still shows reading and writing.
- **Why:** The course asks for disk usage, which can mean space or activity. The space changes slowly, so its average, lowest, and highest values say enough. All tables have room for three columns, so the graphs keep the same width.
- **Alternatives:** A fifth graph, which would make all graphs lower and show an almost flat line. A second axis in the Disk graph, which is hard to read.

## 44. Save exported files in a thread of their own

- **Date:** 2026-12-27 (prompt 49)
- **Status:** Accepted, without the strips since decision 45
- **Decision:** The main thread only draws the page. A thread then saves it, and adds the image to a PDF in strips. Closing the window waits for the file, and is canceled if the export fails.
- **Why:** The window did not react for about half a second. Widgets must be drawn in the main thread, which takes about 0.2 s, but saving does not need it. In a test, Qt blocked all Python threads for about 0.25 s while it added the whole image to a PDF, and with strips but no pause, the window could still wait 0.45 s. With small strips and a pause of 5 ms after each, it waits at most about 0.15 s for the first file and usually 0.02 s for later ones. Saving a PDF takes 0.7 s instead of 0.3 s in return.
- **Alternatives:** Saving the PDF in a thread without strips, which would block the window as before. A separate process, which starts slowly and needs more memory.

## 45. Draw graphs and text straight into PDF files

- **Date:** 2026-12-27 (prompt 50)
- **Status:** Accepted. Replaces the image in decision 39, and the strips in decision 44
- **Decision:** A PDF file contains the graphs as lines and areas, and the text as text. Exported pages use Consolas instead of Cascadia Mono. JPEG files are still made from an image.
- **Why:** The user asked why the PDF contained a picture. The reason was a test before phase 1, in which a graph alone was misplaced. Drawing the whole page of widgets does not have this problem. The graphs are sharp at every size, the text can be selected, and saving takes milliseconds. In Cascadia Mono, which has one file for regular and bold, all text in the PDF became bold.
- **Alternatives:** Keeping the image. Drawing only the text as text, over an image of the graphs.

## 46. Export the whole Live page

- **Date:** 2026-12-27 (prompt 50)
- **Status:** Accepted. Replaces decision 39 for the Live page
- **Decision:** A file of the Live page has the same panels as the window, with the current values, cores, sizes, top programs, and system. This includes the names of the programs, which were left out before.
- **Why:** The user noticed that much of the page was missing in the file, only because it was built like the file of the History page. The names are written only when the user exports the page, and the README points them out. They are still not saved in the database.
- **Alternatives:** Adding only the values without the programs, to keep their names private. Lines instead of dots for the graphs, which would need a second arrangement of the page.

## 47. Make the pages look like tabs

- **Date:** 2026-12-27 (prompt 50)
- **Status:** Accepted
- **Decision:** The open tab has a border and joins the page, and the other one is behind a line across the window. Ctrl+Tab opens the other page.
- **Why:** The user found that two buttons do not feel like tabs. They looked the same as the buttons for actions next to them.
- **Alternatives:** The tabs of Qt, which would have to be painted again to fit the look of a terminal.
