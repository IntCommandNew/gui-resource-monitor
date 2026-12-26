# Design

How the interface looks and behaves, for anyone who changes it. The colors and the font are defined in [theme.py](resource_monitor/ui/theme.py); change them there and here together.

## Idea

The window looks like a monitor in a terminal, such as btop, but works like a normal desktop app: it can be resized, used with the mouse, and read by other tools as real text. The user chose this look over a more common modern one.

- One font with equal character widths.
- Thin boxes, with the title set into the border.
- Graphs made of dots, and meters made of segments.
- The shortcut key of each button is part of the button.

## Layout

```text
Status              Time     [L Hide line] [T Light theme] [P Pause]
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

- Extra room goes to the graphs. The window starts at 1120 by 700 pixels and remembers its last size.
- When there is not enough room, the content scrolls instead of being cut.
- Spacing between parts is 4, 8, 12, or 24 pixels. Corners are square.
- History gets its own view in phase 4. Until then, no control for it is shown.

## Colors

| Role | Dark | Light | Used for |
| --- | --- | --- | --- |
| Background | `#101213` | `#f7f7f3` | Everything behind the content |
| Text | `#e4e6e4` | `#1c1f1f` | Values and titles |
| Muted | `#9aa09f` | `#5a605f` | Names, scales, and notes |
| Dim | `#3a3f40` | `#cfd3d0` | Empty segments of meters, pressed buttons |
| Key | `#f0c674` | `#7d5200` | Shortcut keys on buttons |
| Button | `#2b3031` | `#e0e3df` | Buttons, and the header of tables |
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

- Every graph shows the last five minutes, with the newest value on the right.
- Percentages always go from 0 to 100. Disk and network use the next round number above the highest visible value, and at least 100 KB/s.
- Disk and network show two series: read and received grow up from the middle, and write and sent grow down, on the same scale.
- When several samples share a column, it shows the highest, so that short peaks stay visible.
- Zero is one dot, and missing data is empty.
- Pointing at one graph marks the same moment in all four, with a line and the exact values. The arrow keys do the same. The line button turns this off and on, and the choice is remembered.

## States

| State | What the window shows |
| --- | --- |
| Starting | "Starting..." until the first sample, and "Reading programs..." until the first list |
| Live | "Live, last 5 minutes" |
| Paused | "Paused". The values stay, samples are still collected, and "Resume" catches up |
| No sample for 5 seconds | "No new data" |
| Samples cannot be saved | "History is not being saved." with the file and the reason, below the header, until saving works again |
| Programs cannot be read | "Not available" in both tables |

Buttons change color under the mouse and when pressed, and show a frame when they are selected. They have room for their longest text, so the keys never move.

## Do not

- Put boxes inside boxes.
- Use a metric's color for buttons, text, or decoration.
- Show the meaning of something through color alone.
- Animate anything when new data arrives.
