# Architecture plan

**Status:** approved on 2026-12-26. All phases are built.

This plan explains how the app is built and what each phase adds. The requirements are in [SPECIFICATIONS.md](SPECIFICATIONS.md), and the technology choices are in [DECISION_LOG.md](DECISION_LOG.md).

## Overview

The app reads the system's metrics once per second in a background thread. Each reading, called a sample, goes to the live graphs and to a database. Every two seconds, the same thread also finds the programs that use the most CPU and memory. The history screen reads the database in a second background thread, so the window never waits for either. A third one saves exported files.

```mermaid
flowchart LR
    psutil --> collector
    windows[Windows process list] --> processes
    subgraph sampling thread
        collector --> storage_write[storage: write]
        processes
    end
    subgraph main thread
        live[live view]
        past[history view]
        page[export: draw]
    end
    subgraph history thread
        storage_read[storage: read]
    end
    subgraph export thread
        file[export: save]
    end
    collector -- sample and details --> live
    processes -- top programs --> live
    storage_write --> db[(SQLite)]
    db --> storage_read
    past -- interval --> storage_read
    storage_read -- series and statistics --> past
    live --> page
    past --> page
    page -- PDF content or image --> file
```

## Folder structure

```text
resource_monitor/
    __init__.py
    __main__.py         starts the app: python -m resource_monitor
    sample.py           the data classes: Sample, Details, ProgramUsage, TopPrograms
    collector.py        reads psutil and returns samples and details
    processes.py        finds the programs that use the most CPU and memory
    history.py          recent samples in memory, with a size limit, and statistics
    workers.py          the background threads
    storage.py          SQLite: write, read, summarize, delete old data
    export.py           the exported page, and JPEG and PDF files
    ui/
        __init__.py
        theme.py        colors and fonts
        formatting.py   values as text with units
        widgets.py      panels, meters, buttons, tabs, and labels
        graph.py        the live graph, made of dots
        main_window.py  tabs, theme, pause, export, and shortcuts
        live_view.py    the page with the current values
        history_graph.py    a graph of past values, with zoom and scrolling
        history_view.py     the page with the past values
tests/                  one test file per module, and one for the whole app
typings/                types of the parts of PyQtGraph that are used
requirements.txt        packages needed to run the app
requirements-dev.txt    packages needed to test and check it
.github/workflows/      runs the tests on Linux at every push
```

Only `__main__.py`, `workers.py`, `export.py`, and `ui/` use Qt. The other modules are plain Python, so they can be tested without a window.

Files are added in the phase that needs them. Empty files are not created in advance.

## Data

### Sample (saved)

| Field | Unit | Meaning |
| --- | --- | --- |
| `timestamp` | milliseconds since 1970, UTC | When the sample was taken |
| `cpu_percent` | % | Total CPU load |
| `memory_percent` | % | Memory in use |
| `swap_percent` | % | Page file in use |
| `disk_percent` | % | Space used on the system drive |
| `disk_read_rate`, `disk_write_rate` | bytes per second | Activity of all disks |
| `network_sent_rate`, `network_received_rate` | bytes per second | Traffic of all network adapters |
| `battery_percent` | % | Battery level, missing on computers without a battery |

"Disk usage" can mean space or activity, so the app records both.

Rates are the change in a counter divided by the time that passed. Network adapters are compared one by one, so that connecting or removing one does not look like traffic. A value is missing (`None`) when it cannot be read, or when a counter was reset. Missing values are shown as gaps, never as zero.

### Details (not saved)

These are read with each sample, and shown on the Live page and in its export. They are not saved, so that the database stays small:

- load of each CPU core
- used and total memory and page file, in bytes
- free and total space on the system drive, in bytes
- bytes sent and received since the app started
- whether the computer is plugged in
- time since the computer started

### Top programs (not saved)

The five programs that use the most CPU and the five that use the most memory, updated every two seconds.

- Processes with the same name are added together and shown with their number, because one browser can run dozens of them.
- CPU use is a share of the whole processor, so all programs together reach at most 100%. The system's idle process is left out.
- Program names are not saved, because they show what the user was doing. They are in a file only when the user exports the Live page.

The list works on every system, but it is read differently, because psutil is slow only on Windows:

| System | Read with | Why |
| --- | --- | --- |
| Windows | One direct call to `NtQuerySystemInformation`, through `ctypes` | For each protected process, psutil requests the list of all processes again. With 290 processes, 170 of them protected, that took 1.8 s of full work on one core. One direct call returned the same values in 7 ms. |
| Linux | psutil | It reads small system files for each process and has no such slow path. Reading all processes took at most 20 ms on GitHub's Linux computers, which run fewer processes than a desktop. |
| macOS | psutil | It has no such slow path either, but without administrator rights it can read only the user's own processes. Not measured yet. |

`processes.py` hides this difference: it has one function that reads all processes, and everything else, such as adding up and ranking programs, is shared.

psutil uses the same Windows function internally. Microsoft says that the function may change, so if the call fails, the list is shown as unavailable and everything else continues.

### Database

The file `history.db` is stored in the user's local application data folder, outside the repository. On Windows this is `%LOCALAPPDATA%\Resource Monitor`.

| Table | Content | Kept for |
| --- | --- | --- |
| `samples` | Every sample | 30 days |
| `minute_summaries` | One row per minute: the average, minimum, maximum, and number of values of each metric | 1 year |
| `hour_summaries` | The same for each hour | 1 year |

The second and third tables exist for speed. In a test with 30 days of samples (2.6 million rows with seven values each, 194 MB), summarizing all metrics into 1,000 points took:

| Interval | Time from `samples` |
| --- | --- |
| 1 hour | 9 ms |
| 1 day | 143 ms |
| 1 week | 1.1 s |
| 30 days | 4.7 s |

Intervals of up to one day are therefore read from `samples`, those of up to 60 days from `minute_summaries`, which has 60 times fewer rows, and longer ones from `hour_summaries`. Keeping the minimum and maximum means that short peaks stay visible in long intervals. Short intervals from more than 30 days ago are also read from `minute_summaries`.

An interval rarely begins and ends with a whole minute or hour. The incomplete hours at its limits are therefore read from the minutes, and the incomplete minutes from the samples, so that the statistics contain only values from inside the interval. Samples are deleted after 30 days, so if a limit is older, its whole minute counts.

The finished `storage.py` was measured with full tables, 30 days of samples and one year of summaries, with all nine values:

| What | Result |
| --- | --- |
| Size of the file | 388 MB, of which the samples need 222 MB |
| Saving one sample | 0.29 ms (median), 7 ms (slowest of 3,000) |
| Reading 1 hour, 1 day, 1 week, 30 days | 26 ms, 238 ms, 83 ms, 243 ms |
| Reading 60 days | 0.5 s |
| Reading 1 year | 70 ms, and 2.7 s before phase 6 added the hours |

- Each sample is saved at once, together with the new summaries of its minute and hour, so a crash loses at most the last sample. A power failure can lose the last few.
- Old rows are deleted with every new sample, at most 1,000 at a time, so that no sample has to wait for a long deletion. The space is used again, but the file does not shrink.
- When the app opens a database without `hour_summaries`, or with missing hours, it calculates them from the minutes. This took 3.7 s for a full year, and happens once. Until then, long intervals are read from the minutes.
- An interval is returned as at most about 1,000 points. Each has the average, minimum, maximum, and number of values of every metric. Times without samples have no point.

### Exported files

`export.py` puts a title and the content on a page that is never shown. For the Live page, the content is a second `LiveView` with the values that the window shows. For the History page, it is a graph and a table for each metric.

- **PDF:** the page is drawn straight into the file, so the graphs are lines and areas, and the text can be selected. Such a file has 0.03 MB for the Live page, and 0.3 MB for a day of history with 1,000 points.
- **JPEG:** the page is drawn as an image with 300 dots per inch. Such a file has 2 to 3 MB.

Drawing takes 0.1 to 0.3 s in the main thread, because widgets cannot be used in another one. A thread of its own then saves the file. This takes about 0.2 s for JPEG, because the image has to be compressed, and a few milliseconds for PDF.

## Threads

| Thread | Work | Rule |
| --- | --- | --- |
| Main | Window, graphs, drawing the exported page | Never reads metrics or the database |
| Sampling | Reads metrics (about 15 ms) and saves them once per second, and reads the process list (about 7 ms) every two seconds | The only one that writes to the database |
| History | Reads intervals and statistics | Opens the database as read-only |
| Export | Saves one drawn page as a file, then ends | Runs only during an export, one at a time |

- The sampling and the history thread send their results through Qt signals. The window reads the result of an export only after its thread has ended.
- The sampling thread creates the collector itself, because psutil remembers earlier CPU times separately for each thread.
- Each thread opens its own database connection. SQLite's write-ahead log lets one thread read while the other writes.
- Zooming quickly can cause many requests. The history view waits until the movement stops, and ignores answers to older requests. A new request also ends the reading of an older one.
- Pausing the window only freezes what it shows. Sampling continues.
- When the window closes, the sampling thread finishes its current step, and the history thread ends its reading. Both then stop. If a file is still being exported, the window first waits for it.

## Speed and memory

Measured in phase 6 on the development computer, with a window of 1600 by 900 pixels at 150% display scaling:

| What | Result |
| --- | --- |
| Live page, for each sample | 14 ms to read the metrics in the background, and 14 ms to draw |
| Moving the line on the Live page | 10 ms |
| Moving the line on the History page | 12 to 15 ms |
| Scrolling the history of an hour, a month | about 35 ms, 67 ms |
| Processor time of the running app | 2.5% of one core |
| Memory | 137 MB in use |

- PyQtGraph prepares a graph while painting it, which made Qt paint every graph twice. `HistoryGraph` now prepares it before.
- NumPy's library for matrices reserves about 30 MB for each core and starts a thread for each. The app does not need it, so `resource_monitor/__init__.py` limits it to one thread. At the start, the app reserves 62 MB instead of 298 MB on a computer with 8 cores. The memory in use stays the same.

## Errors

- **A metric cannot be read:** its value is missing in that sample, and the others continue.
- **The database cannot be opened or written:** live monitoring continues, and the window says that history is not being saved, and why. The app tries again with every sample. It never deletes or replaces a damaged file, because the user may want to repair it.
- **The history cannot be read:** the history view says why, and choosing an interval tries again. A database that does not exist yet is shown as an empty history.
- **An export fails:** the window says why, and the user can choose another place. A file that already exists is replaced only when the new one is complete. If the export fails while the window is being closed, the window stays open to say so.
- Errors go to `resource_monitor.log`, next to the database. It is limited to 1 MB, plus one older file of the same size.

## Phases

Each phase ends with passing tests, a code review with every finding fixed, updated documents and skills, and one commit.

| Phase | Adds | Works at the end | Main tests |
| --- | --- | --- | --- |
| 1. Collection | `sample`, `collector`, `processes`, `history`, and a simple loop in `__main__` | `python -m resource_monitor` prints the metrics every second and the top programs every two seconds | Rates, counter resets, unreadable metrics, memory limit, program ranking, reused process numbers, failed process call |
| 2. Live display | Sampling thread, `theme`, `formatting`, `widgets`, `graph`, `main_window`, `live_view`, and `DESIGN.md` | A window with live graphs and current, average, and highest values, the details, and the top programs; it can be paused, and switched between dark and light | Updates reach the graphs, the window stays responsive, threads stop on closing |
| 3. Storage | `storage`, and saving in the sampling thread | Samples are saved and can be read back after a restart | Saving and reading, minute summaries, deleting old data, locked or damaged file |
| 4. History | History thread, `history_graph`, and `history_view` | Preset and custom intervals, zoom, scrolling, choice of metrics, statistics | Interval limits, gaps, time changes, old answers ignored |
| 5. Export | `export`, and one export button for both pages | JPEG and PDF files with title, labels, units, legend, interval, and time | Files open, have the right content, and failures are reported |
| 6. Refinement | Missing tests, speed and memory improvements, interface polish | The complete app | Full run of several hours, coverage, large database |

The window replaced the loop in `__main__` from phase 1. The graphs of the history are drawn with PyQtGraph lines, because the dots of the live graph are too coarse for zooming.

The full run took 6.1 hours at normal speed, with a break of 19 minutes in which the computer slept. The app continued by itself afterwards. While the computer was awake, 22,073 of about 22,076 expected samples were saved, and no error was logged.

## Scope

- **Filtering:** the user can choose the metrics and the interval to show.
- **Closing the window** stops recording. The app does not record in the background.
- **Left for after phase 6:** GPU load and memory, which need separate code for Windows.
- **Left out:** CPU frequency (it never changed in a test), temperatures and fan speeds (psutil cannot read them on Windows), and technical counters such as context switches.
- **Appearance:** described in [DESIGN.md](DESIGN.md).
