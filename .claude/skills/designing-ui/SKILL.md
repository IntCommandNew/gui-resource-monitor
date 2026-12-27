---
name: designing-ui
description: UI and UX rules for the gui-resource-monitor desktop app (PySide6 and PyQtGraph). Use whenever planning, building, changing, or reviewing windows, layouts, widgets, graphs, colors, themes, icons, interface text, or exported graphs here, even if the user does not mention a skill.
---

# Designing the interface

## Context

Last checked: 2026-12-27.

- **Product:** desktop resource monitor for Windows. Users glance at it to see the current load, and explore past usage when something was slow.
- **Look:** inspired by terminal monitors such as btop, chosen by the user over a modern look. `DESIGN.md` describes it and has priority over the general rules below, for example about the font.
- **Phase:** phases 1 (collection), 2 (live window), 3 (storage), 4 (history), 5 (export), and 6 (refinement) are built.
- **Screens:** live CPU, memory, disk, and network, with details such as each core, sizes, battery, and uptime, and the top five programs by CPU and memory (phase 2); history with intervals, zoom, scrolling, and filters (phase 4); JPEG and PDF export (phase 5).
- **Tools:** PySide6 widgets that paint themselves, colored by the window's palette (`theme.py`) without style sheets. PyQtGraph for the graphs of the history, also in its export. Its axes, curves, and bars get their colors in `history_graph.py`.
- **Decided:** a dark and a light theme, with a button that switches between them. Live and History are two tabs in the header (`TabButton`), which must look like tabs and not like buttons, and the history has one graph per metric below each other. The used disk space is a column of the statistics, not a graph. The user dislikes controls that cannot be used: hide them, except where the layout would jump. Buttons get the focus only through the Tab key. In a narrow window, the panels of the Live page are below each other, and the page never scrolls sideways at the default text size.
- **Export:** one button in the header exports the open page. A file has one landscape A4 page, always in the colors for paper (`PAPER`). For Live, it has everything that the page shows, and for History, all visible graphs. PDF files contain lines and text, not images.

## Process

1. **Name the task.** Who uses this screen, for what, and what must they see first?
2. **Plan before coding.** For a new screen, sketch the layout and list the states. Agree with the user on the direction of a new view before building it.
3. **Keep `DESIGN.md` current:** colors by role, text, spacing, states, and what not to do. Keep the same colors in `theme.py`. Do not scatter colors or sizes through the code.
4. **Build** with the rules below.
5. **Look at it.** Take screenshots with realistic data and compare them with `DESIGN.md`. Fix what you see and look again.

## Do

This is a working tool, so it should feel familiar and precise. Its personality comes from type, color, density, and one memorable detail, not from unusual controls.

### Layout

- Give each screen one main element, then supporting ones. Blur your eyes: the order should still be clear.
- Group with spacing before adding boxes. Take all spacing from one scale: 4, 8, 12, 16, 24, 32.
- Use Qt layouts, never fixed positions. Set a sensible minimum window size and remember the last size.
- Always show where the user is. Keep the few main screens visible, not behind a menu button.

### Type and text

- Use one font family, normally the system's, with few sizes and clear weight differences.
- Use digits of equal width for changing numbers, so that they do not jump: `font.setFeature(QFont.Tag("tnum"), 1)`.
- Always show units, and keep the number format stable.
- Use sentence case and plain words. Buttons name their action: "Export PDF", not "Submit".
- Errors say what happened and what to do next.

### Color

- Define colors by role: background, surface, border, text, muted text, accent, warning, error, and one per metric.
- Keep the accent for actions, selection, and focus. Use warning and error colors only for real states.
- Contrast is at least 4.5:1 for text, and 3:1 for large text, icons, control borders, and graph lines. Calculate it.
- Never use color as the only signal. Add a label, icon, or line style.
- In a dark theme, avoid pure black and pure white, make raised surfaces lighter, and soften strong colors. Design each theme on its own; do not invert one.

### Graphs

- Use lines for values over time. CPU, memory, disk, and network each keep the same color on every screen.
- Never use two different vertical axes in one graph. Use separate graphs with the same time axis.
- Fix percentages to 0-100. Let disk and network scale to their data, without jumping at every update.
- Use few, faint grid lines and lines about 2 px wide. No 3D, shadows, or decorative gradients.
- Show the current value as text beside its graph, and the exact value and time on hover.
- Show missing data as a gap, never as zero or a joined line.
- In history, offer preset and custom intervals, keep active filters visible, and show "Reset zoom" while zoomed.
- Let the user pause the live graph, and show clearly when it is paused or out of date.
- Exports need a title, labels, units, a readable legend, the interval, and the creation time. They must be readable on paper.

### Controls and states

- Use standard Qt controls. Give each one normal, hover, focus, pressed, and disabled styles.
- Design the loading, empty, error, and very-much-data states of every screen. An empty screen says why it is empty and what to do.
- React within 100 ms. Show progress after about 300 ms, and offer Cancel for long work.
- Report finished work without a dialog. Use dialogs only when the user must decide.
- Confirm actions that cannot be undone, and name what will be lost.

### Accessibility

- Everything works with the keyboard, in a logical tab order, with visible focus and shortcuts for common actions.
- Give icon-only buttons a tooltip and an accessible name (`setAccessibleName`).
- Click targets are at least 24 by 24 px.
- Respect the system's text size, display scaling, and reduced motion settings.
- Animate only to explain a change, for 150-250 ms, and never when data refreshes.

## Do not

These are common signs of a careless, generated interface:

- Purple or blue gradients, glowing edges, glass effects, or gradient text.
- Near-black with one neon accent, chosen only because the app is technical.
- A box around everything, boxes inside boxes, or a row of identical cards.
- Rows of gauges, rings, or big numbers that repeat what a graph already shows.
- A colored bar down one side of a rounded box.
- Small capital labels above headings, or numbered sections that are not steps.
- Emoji or text symbols as icons, or icons from different sets.
- A monospaced font just to look technical.
- Pale gray text on gray.
- Several buttons that all look like the main one.
- Actions that appear only on hover.
- Invented sample data left in the app, or marketing text.

## Qt notes

- Most design advice is written for the web. QSS has no transitions, `box-shadow`, or variables. Use `QPropertyAnimation` if motion is needed, borders and surface colors for depth, and Python values for the colors.
- When QSS changes a control, restyle all its states, especially `:focus`, because the native ones can disappear.
- At 125% to 175% display scaling, a 1 px line at the edge of a widget can fall between two pixels and disappear. Draw a frame as two filled boxes, and test it at several positions.
- Follow the system theme through `QStyleHints.colorScheme()`.
- PyQtGraph does not read QSS. Set its background, axes, and pens from the same color module.
- Check at 100% and 150% display scaling, at the minimum window size, and maximized.

## Sources

These rules are condensed from public design repositories. See [references/sources.md](references/sources.md) for the list and for when to consult them again.

The rule for keyboard characters in the `writing-code` skill applies to interface text and QSS. Finish with the steps in `.claude/skills/MAINTENANCE.md`.
