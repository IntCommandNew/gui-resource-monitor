# Design

How the interface looks and behaves, for anyone who changes it. The colors and the fonts are defined in [theme.py](resource_monitor/ui/theme.py); change them there and here together.

## Idea

The window looks like a monitor in a terminal, such as btop, but works like a normal desktop app: it can be resized, used with the mouse, and read by other tools as real text. The user chose this look over a more common modern one.

- One font with equal character widths.
- Thin boxes, with the title set into the border.
- Graphs made of dots, and meters made of segments.
- The shortcut key of each button is part of the button.

## Layout

The header has a tab for each page. The open one has a border and joins the page, because the line below the header stops there. The other one is lower and behind the line. The Live page:

```text
+--------+
| V Live | H History   [P Pause] [L Hide line] [T Light theme] [E Export...]
+        +------------------------------------------------------------------
Status                       Time
+- CPU ------------------------------------------------ up 0 d 6 h --+
| graph of the last 5 minutes                  | values and cores    |
+--------------------------------------------------------------------+
+- Memory ------------++- Disk --------------++- Network ------------+
| values, then graph  || values, then graph  || values, then graph   |
+---------------------++---------------------++----------------------+
+- Most CPU ---------------++- Most memory ------------++- System ---+
+--------------------------++--------------------------++------------+
Keys
```

The History page, with the same header but without Pause:

```text
         +-----------+
  V Live | H History |          [L Hide line] [T Light theme] [E Export...]
---------+           +----------------------------------------------------
[F1 Hour] [F2 Day] [F3 Week] [F4 Month] [F5 Year] [F6 Custom...]
Interval               [PgUp Earlier] [PgDn Later] [0 Reset zoom]
Show [C CPU] [M Memory] [D Disk] [N Network]               Message
+- CPU --------------------------------------------------------------+
| graph of the interval                   | average, lowest, highest |
+--------------------------------------------------------------------+
+- Memory, Disk, and Network, each the same, below each other -------+
Keys
```

- The table next to the Disk graph also has the used space of the system drive, and the one for Memory the page file. These are not drawn.
- All graphs of the history have the same width and time axis. The times are below the last one.
- Extra room goes to the graphs. The window starts at 1120 by 700 pixels and remembers its last size.
- In a narrow window, Memory, Disk, and Network are below each other, and System is below the two tables of programs. This happens exactly when the three graphs do not fit next to each other.
- The window is at least 760 by 480 pixels, so that the header fits. When there is not enough height, or the text is large, the content scrolls instead of being cut.
- Spacing between parts is 4, 8, 12, 16, or 24 pixels, and 2 between the tabs. Corners are square.
- Pausing is possible only on the Live page, so its button is hidden on the other. It is the first of the four, so that the others stay in place.

## Colors

| Role | Dark | Light | Used for |
| --- | --- | --- | --- |
| Background | `#101213` | `#f7f7f3` | Everything behind the content |
| Text | `#e4e6e4` | `#1c1f1f` | Values and titles |
| Muted | `#9aa09f` | `#5a605f` | Names, scales, and notes, the meters of the system, and the line and border of the tabs |
| Dim | `#3a3f40` | `#cfd3d0` | Empty segments of meters, pressed buttons |
| Key | `#f0c674` | `#7d5200` | Shortcut keys on buttons |
| Button | `#2b3031` | `#e0e3df` | Buttons, the tab that is not open, and the header of tables |
| Button, mouse over it | `#363c3e` | `#d3d7d2` | |
| CPU | `#3c8ff4` | `#255691` | Graph, meters, and border |
| Memory | `#ec7c0e` | `#be6517` | Graph, meter, and border |
| Disk | `#22b988` | `#2d9570` | Graph and border |
| Network | `#ab4a7d` | `#941862` | Graph and border |

- A metric has the same color on every screen. Its color is never used for anything else.
- Text has a contrast of at least 4.5:1 and graphs at least 3:1, which `tests/test_theme.py` checks.
- The four metric colors can also be told apart with the common kinds of color blindness, checked with a script when they were chosen.
- The window follows the system's theme until the user presses the theme button. After that, the choice is remembered.

## Text

- The font is Cascadia Mono, or Consolas or DejaVu Sans Mono where it is missing. It is 13 pixels high at the default Windows text size, and grows with it.
- There is one size. Current values and titles are bold, and less important text is muted.
- Sizes have at most three digits before the unit, and labels keep their width, so numbers do not jump.
- A value that could not be read is "n/a", never zero.

## Graphs

These rules apply to both pages:

- Percentages always go from 0 to 100. Disk and network use the next round number above the highest visible value, and at least 100 KB/s.
- Disk and network show two series: read and received grow up from the middle, and write and sent grow down, on the same scale.
- Missing data is empty.
- Pointing at one graph marks the same moment in all four, with a line and the exact values. The arrow keys do the same. The line button turns this off and on, and the choice is remembered.

The Live page draws dots:

- Every graph shows the last five minutes, with the newest value on the right.
- When several samples share a column, it shows the highest, so that short peaks stay visible. Zero is one dot.

The History page draws lines, because dots are too coarse for zooming:

- If a point stands for several samples, a thin line shows the averages. A paler area behind it reaches from the lowest to the highest values, so that short peaks stay visible. Otherwise, a thicker line goes through every sample. A text above the graphs says which of the two is shown.
- An average is drawn in the middle of the time that it covers.
- The time at the marked moment is exactly that of the marking line, so it fits the times below the graphs. The values are those of the nearest point, which has a dot.
- The text at the marking line shows the average and, if it differs, the highest value of the point, such as "22% (max 31%)". If the graph is too narrow for this text, the part in parentheses is left out.

## Exported files

The Export button saves what the open page shows as one landscape A4 page. Every page begins with the title, the interval, the creation time, and what the dots or lines show.

- **Live page:** the same panels as in the window, with the programs, the cores, and the system. It shows the moment when the user pressed Export, or paused.
- **History page:** a panel for each metric, with the graph, the statistics, and a legend. Metrics that are hidden are left out, and the others get their room.

- The page always has the colors of the light theme, but on white (`#ffffff`), so that it can be printed.
- The legend of the history names each line and its direction, and the area if there is one.
- The font is Consolas, Menlo, or DejaVu Sans Mono, because regular text in Cascadia Mono would be bold in a PDF file.
- If the content does not fit, for example with hundreds of cores, all of it becomes smaller.
- The size of the text does not depend on the system. It is about 10 points high on paper.

## States

| State | What the window shows |
| --- | --- |
| Starting | "Starting..." until the first sample, and "Reading programs..." until the first list |
| Live | "Live, last 5 minutes" |
| Paused | "Paused". The values stay, samples are still collected, and "Resume" catches up |
| No sample for 5 seconds | "No new data" |
| Samples cannot be saved | "History is not being saved." with the file and the reason, below the header, until saving works again |
| History is being read for more than 0.3 seconds | "Loading...", and no statistics, because the old ones are of another interval |
| No samples in the interval | "No data in this interval" |
| All metrics are hidden | "All metrics are hidden" |
| History cannot be read | "The history could not be read." with the reason, and that choosing an interval tries again |
| A custom interval is impossible | Any time can be entered. When a field is finished, the dialog explains what is wrong, and "Show interval" is disabled. The dialog first shows the same minutes as the page |
| File is being exported | "Exporting to" with the file, below the header. Export does nothing until it is finished. Closing the window waits for the file |
| Export finished | "Exported to" with the file, below the header, for 10 seconds |
| Nothing to export | The reason, such as "The interval has no data", for 10 seconds, instead of the save dialog |
| Export failed | "The graphs could not be exported to" with the file, the reason, and what to do, until the next export. If the window was being closed, it stays open |
| Programs cannot be read | "Not available" in both tables |

A checked button, such as the chosen interval or a visible metric, has bold text over a line. A disabled one has muted text. Buttons change color under the mouse and when pressed, and show a frame when they were selected with the Tab key. Clicking does not select a button, because the frame would stay there while the user continues with shortcut keys. Enter and Space click the selected button. They have room for their longest text, so the keys never move.

## Do not

- Put boxes inside boxes.
- Use a metric's color for buttons, text, or decoration.
- Show the meaning of something through color alone.
- Animate anything when new data arrives.
