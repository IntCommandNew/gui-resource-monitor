"""The view of the current values and the last five minutes."""

from collections.abc import Callable, Sequence

from PySide6.QtGui import QPainter, QPaintEvent
from PySide6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from resource_monitor.history import summarize
from resource_monitor.processes import TOP_COUNT
from resource_monitor.sample import (
    Details,
    ProgramUsage,
    Sample,
    TopPrograms,
)
from resource_monitor.ui.formatting import (
    MISSING,
    format_bytes,
    format_duration,
    format_percent,
    format_rate,
)
from resource_monitor.ui.graph import SPAN_SECONDS, DotGraph, Values
from resource_monitor.ui.theme import Metric, theme_of
from resource_monitor.ui.widgets import (
    ElidedLabel,
    Meter,
    Panel,
    make_label,
)

_GAP = 8
_SMALL_GAP = 4

# With more cores than this, their meters no longer fit.
_MAX_CORE_METERS = 16


class CoreGrid(QWidget):
    """The load of each CPU core, with a meter if there is room."""

    def __init__(self) -> None:
        """Create a grid that is filled by the first loads."""
        super().__init__()
        self._grid = QGridLayout(self)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setHorizontalSpacing(_GAP)
        self._grid.setVerticalSpacing(0)
        self._labels: list[QLabel] = []
        self._meters: list[Meter] = []

    def set_loads(self, loads: Sequence[float] | None) -> None:
        """Show one percentage per core, or that they are missing."""
        if loads is None:
            for label in self._labels:
                label.setText(MISSING)
            for meter in self._meters:
                meter.set_value(None)
            return
        if len(loads) != len(self._labels):
            self._build(len(loads))
        for label, load in zip(self._labels, loads, strict=True):
            label.setText(format_percent(load))
        # There are no meters when there are too many cores.
        for meter, load in zip(self._meters, loads, strict=False):
            meter.set_value(load)

    def _build(self, count: int) -> None:
        """Replace the content with widgets for that many cores."""
        for widget in self.findChildren(QWidget):
            self._grid.removeWidget(widget)
            widget.deleteLater()
        self._labels.clear()
        self._meters.clear()
        has_meters = count <= _MAX_CORE_METERS
        rows = -(-count // (2 if has_meters else 4))
        for index in range(count):
            column, row = divmod(index, rows)
            column *= 3
            self._grid.addWidget(
                make_label(f"C{index}", muted=True), row, column
            )
            if has_meters:
                meter = Meter(Metric.CPU)
                self._meters.append(meter)
                self._grid.addWidget(meter, row, column + 1)
            label = make_label(right=True, characters=4)
            self._labels.append(label)
            self._grid.addWidget(label, row, column + 2)


class ValueTable(QWidget):
    """Current, average, and highest values, with one row per series."""

    def __init__(
        self,
        names: Sequence[str],
        format_value: Callable[[float | None], str],
    ) -> None:
        """Create a table with a row for each name."""
        super().__init__()
        self._format_value = format_value
        grid = QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(_GAP)
        grid.setVerticalSpacing(0)
        grid.setColumnStretch(0, 1)
        for column, text in enumerate(("Now", "Average", "Highest"), 1):
            grid.addWidget(make_label(text, muted=True, right=True), 0, column)
        self._rows: list[tuple[QLabel, QLabel, QLabel]] = []
        for row, name in enumerate(names, 1):
            grid.addWidget(make_label(name, bold=True), row, 0)
            labels = (
                make_label(bold=True, right=True, characters=9),
                make_label(muted=True, right=True, characters=9),
                make_label(muted=True, right=True, characters=9),
            )
            for column, label in enumerate(labels, 1):
                grid.addWidget(label, row, column)
            self._rows.append(labels)

    def set_values(self, *series: Values) -> None:
        """Show the last value of each series, and its statistics."""
        for labels, values in zip(self._rows, series, strict=True):
            average, highest = summarize(values)
            for label, value in zip(
                labels, (values[-1], average, highest), strict=True
            ):
                label.setText(self._format_value(value))


class ProgramTable(QWidget):
    """The top programs, with their number of processes and use."""

    def __init__(self) -> None:
        """Create an empty table."""
        super().__init__()
        grid = QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(_GAP)
        grid.setVerticalSpacing(0)
        grid.setColumnStretch(0, 1)
        self._header = make_label("Program", muted=True, bold=True)
        grid.addWidget(self._header, 0, 0)
        for column, text in enumerate(("Processes", "CPU", "Memory"), 1):
            label = make_label(text, muted=True, bold=True, right=True)
            grid.addWidget(label, 0, column)
        self._rows: list[tuple[ElidedLabel, QLabel, QLabel, QLabel]] = []
        for row in range(1, TOP_COUNT + 1):
            labels = (
                ElidedLabel(),
                make_label(muted=True, right=True),
                make_label(right=True, characters=6),
                make_label(right=True, characters=7),
            )
            for column, label in enumerate(labels):
                grid.addWidget(label, row, column)
            self._rows.append(labels)
        self._rows[0][0].setText("Reading programs...")

    def set_programs(self, programs: Sequence[ProgramUsage] | None) -> None:
        """Show the programs, or that they are not available."""
        for labels in self._rows:
            for label in labels:
                label.clear()
            labels[0].setToolTip("")
        if programs is None:
            self._rows[0][0].setText("Not available")
            return
        # There can be fewer programs than rows.
        for labels, program in zip(self._rows, programs, strict=False):
            name, processes, cpu, memory = labels
            name.setText(program.name)
            name.setToolTip(program.name)
            processes.setText(str(program.process_count))
            cpu.setText(format_percent(program.cpu_percent, 1))
            memory.setText(format_bytes(program.memory_bytes))

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        """Draw a stripe behind the names of the columns."""
        header = self._header.geometry()
        QPainter(self).fillRect(
            0,
            header.top(),
            self.width(),
            header.height(),
            theme_of(self).button,
        )


class LiveView(QWidget):
    """Graphs, values, details, and top programs.

    The panels are next to each other, or below each other if there is
    not enough room.
    """

    def __init__(self) -> None:
        """Create the view without any values."""
        super().__init__()
        self._cursor: int | None = None
        self._line_enabled = True
        self._cpu_graph = DotGraph(
            Metric.CPU,
            "CPU load in the last 5 minutes",
            format_percent,
            100,
            shows_age=True,
        )
        self._memory_graph = DotGraph(
            Metric.MEMORY,
            "Memory use in the last 5 minutes",
            format_percent,
            100,
        )
        self._disk_graph = DotGraph(
            Metric.DISK,
            "Disk activity in the last 5 minutes",
            format_rate,
        )
        self._network_graph = DotGraph(
            Metric.NETWORK,
            "Network traffic in the last 5 minutes",
            format_rate,
        )
        self._graphs = (
            self._cpu_graph,
            self._memory_graph,
            self._disk_graph,
            self._network_graph,
        )
        for graph in self._graphs:
            graph.hovered.connect(self.set_cursor)

        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(_GAP)
        self._metric_grid = QGridLayout()
        self._lower_grid = QGridLayout()
        for grid in (self._metric_grid, self._lower_grid):
            grid.setSpacing(_GAP)
        self._layout.addWidget(self._make_cpu_panel(), 1)
        self._layout.addLayout(self._metric_grid)
        self._layout.addLayout(self._lower_grid)
        self._metric_panels = self._make_metric_panels()
        self._program_panels = self._make_program_panels()
        self._system_panel = self._make_system_panel()
        for index, panel in enumerate(self._program_panels):
            self._lower_grid.addWidget(panel, 0, index)
            self._lower_grid.setColumnStretch(index, 3)
        self._is_narrow = False
        self._arrange()

    def fit_width(self, width: int) -> None:
        """Arrange the panels for that much room, in pixels."""
        needed = _GAP * (len(self._metric_panels) - 1) + sum(
            panel.minimumSizeHint().width() for panel in self._metric_panels
        )
        is_narrow = width < needed
        if is_narrow != self._is_narrow:
            self._is_narrow = is_narrow
            self._arrange()

    def show_samples(
        self, samples: Sequence[Sample], details: Details
    ) -> None:
        """Show samples, from oldest to newest, and the newest details.

        There must be at least one sample.
        """
        newest = samples[-1]
        timestamps = [sample.timestamp for sample in samples]
        cpu = [sample.cpu_percent for sample in samples]
        memory = [sample.memory_percent for sample in samples]
        swap = [sample.swap_percent for sample in samples]
        read = [sample.disk_read_rate for sample in samples]
        write = [sample.disk_write_rate for sample in samples]
        received = [sample.network_received_rate for sample in samples]
        sent = [sample.network_sent_rate for sample in samples]

        self._cpu_graph.set_samples(timestamps, cpu)
        self._memory_graph.set_samples(timestamps, memory)
        self._disk_graph.set_samples(timestamps, read, write)
        self._network_graph.set_samples(timestamps, received, sent)
        self._cpu_table.set_values(cpu)
        self._memory_table.set_values(memory, swap)
        self._disk_table.set_values(read, write)
        self._network_table.set_values(received, sent)

        self._cores.set_loads(details.core_percents)
        self._memory_meter.set_value(newest.memory_percent)
        self._cpu_panel.set_note(f"up {format_duration(details.uptime)}")
        self._memory_panel.set_note(
            _format_pair(details.memory_used, "of", details.memory_total)
        )
        self._disk_panel.set_note(
            _format_pair(details.disk_free, "free of", details.disk_total)
        )
        self._network_panel.set_note(
            f"{format_bytes(details.network_received_total)} in,"
            f" {format_bytes(details.network_sent_total)} out"
        )
        self._drive_meter.set_value(newest.disk_percent)
        self._drive.setText(format_percent(newest.disk_percent))
        self._battery_meter.set_value(newest.battery_percent)
        self._battery.setText(format_percent(newest.battery_percent))
        power = {True: "plugged in", False: "on battery", None: MISSING}
        self._power.setText(power[details.power_plugged])
        self._swap.setText(
            _format_pair(details.swap_used, "of", details.swap_total)
        )

    def show_programs(self, top: TopPrograms | None) -> None:
        """Show the top programs, or that they are not available."""
        self._by_cpu.set_programs(top.by_cpu if top else None)
        self._by_memory.set_programs(top.by_memory if top else None)

    def set_cursor(self, age: int | None) -> None:
        """Mark the same moment, some seconds ago, in every graph.

        This does nothing while the line is turned off.
        """
        if not self._line_enabled:
            return
        self._cursor = age
        for graph in self._graphs:
            graph.set_cursor(age)

    def set_line_enabled(self, enabled: bool) -> None:
        """Turn the line that marks a moment on, or hide it."""
        self.set_cursor(None)
        self._line_enabled = enabled

    def move_cursor(self, seconds: int) -> None:
        """Move the cursor into the past, or back if negative.

        Without a cursor, it starts at the newest sample.
        """
        age = 0 if self._cursor is None else self._cursor + seconds
        self.set_cursor(min(SPAN_SECONDS, max(0, age)))

    def _arrange(self) -> None:
        """Put the panels below the CPU next to or below each other."""
        narrow = self._is_narrow
        for index, panel in enumerate(self._metric_panels):
            row, column = (index, 0) if narrow else (0, index)
            self._metric_grid.removeWidget(panel)
            self._metric_grid.addWidget(panel, row, column)
            # The first row and column are always used. The others must
            # not keep any room when they are empty.
            self._metric_grid.setRowStretch(
                index, 1 if narrow or not index else 0
            )
            self._metric_grid.setColumnStretch(
                index, 0 if narrow and index else 1
            )
        # Every row of graphs is as high as the CPU.
        rows = len(self._metric_panels) if narrow else 1
        self._layout.setStretchFactor(self._metric_grid, rows)

        self._lower_grid.removeWidget(self._system_panel)
        if narrow:
            self._lower_grid.addWidget(self._system_panel, 1, 0, 1, 2)
        else:
            self._lower_grid.addWidget(self._system_panel, 0, 2)
        self._lower_grid.setColumnStretch(2, 0 if narrow else 2)

    def _make_cpu_panel(self) -> Panel:
        """Return the panel with the CPU graph and the cores."""
        self._cpu_panel = Panel("CPU", Metric.CPU)
        self._cpu_table = ValueTable(("Total",), format_percent)
        self._cores = CoreGrid()
        side = QVBoxLayout()
        side.setSpacing(_GAP)
        side.addWidget(self._cpu_table)
        side.addWidget(self._cores)
        side.addStretch()
        layout = QHBoxLayout(self._cpu_panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(3 * _GAP)
        layout.addWidget(self._cpu_graph, 1)
        layout.addLayout(side)
        return self._cpu_panel

    def _make_metric_panels(self) -> tuple[Panel, ...]:
        """Return the panels of memory, disk, and network."""
        self._memory_panel = Panel("Memory", Metric.MEMORY)
        self._memory_table = ValueTable(("Used", "Page file"), format_percent)
        self._memory_meter = Meter(Metric.MEMORY)
        self._disk_panel = Panel("Disk", Metric.DISK)
        self._disk_table = ValueTable(("Read", "Write"), format_rate)
        self._network_panel = Panel("Network", Metric.NETWORK)
        self._network_table = ValueTable(("Received", "Sent"), format_rate)
        for panel, table, line, graph in (
            (
                self._memory_panel,
                self._memory_table,
                self._memory_meter,
                self._memory_graph,
            ),
            (
                self._disk_panel,
                self._disk_table,
                make_label("Up: read   Down: write", muted=True),
                self._disk_graph,
            ),
            (
                self._network_panel,
                self._network_table,
                make_label("Up: received   Down: sent", muted=True),
                self._network_graph,
            ),
        ):
            layout = QVBoxLayout(panel)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(_SMALL_GAP)
            layout.addWidget(table)
            layout.addWidget(line)
            layout.addWidget(graph, 1)
        return self._memory_panel, self._disk_panel, self._network_panel

    def _make_program_panels(self) -> tuple[Panel, ...]:
        """Return the panels of the programs that use the most."""
        self._by_cpu = ProgramTable()
        self._by_memory = ProgramTable()
        panels: list[Panel] = []
        for title, table in (
            ("Most CPU", self._by_cpu),
            ("Most memory", self._by_memory),
        ):
            panel = Panel(title)
            layout = QVBoxLayout(panel)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.addWidget(table)
            panels.append(panel)
        return tuple(panels)

    def _make_system_panel(self) -> Panel:
        """Return the panel with the drive, battery, and page file."""
        self._drive_meter = Meter()
        self._drive = make_label(right=True)
        self._battery_meter = Meter()
        self._battery = make_label(right=True)
        self._power = make_label(right=True)
        self._swap = make_label(right=True)
        panel = Panel("System")
        grid = QGridLayout(panel)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(_GAP)
        grid.setVerticalSpacing(0)
        grid.setColumnStretch(1, 1)
        for row, name in enumerate(("Drive", "Battery", "Power", "Page file")):
            grid.addWidget(make_label(name, muted=True), row, 0)
        grid.addWidget(self._drive_meter, 0, 1)
        grid.addWidget(self._drive, 0, 2)
        grid.addWidget(self._battery_meter, 1, 1)
        grid.addWidget(self._battery, 1, 2)
        grid.addWidget(self._power, 2, 1, 1, 2)
        grid.addWidget(self._swap, 3, 1, 1, 2)
        grid.setRowStretch(4, 1)
        return panel


def _format_pair(first: int | None, words: str, second: int | None) -> str:
    """Return two sizes, such as "8.0 GB of 16.0 GB"."""
    return f"{format_bytes(first)} {words} {format_bytes(second)}"
