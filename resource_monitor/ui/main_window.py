"""The main window, which holds the views and the controls."""

from pathlib import Path

from PySide6.QtCore import (
    QByteArray,
    QSettings,
    QStandardPaths,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import QCloseEvent, QKeySequence, QResizeEvent, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QMainWindow,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from resource_monitor.export import (
    LiveReport,
    Report,
    draw_report,
    make_live_report,
    suggest_name,
)
from resource_monitor.history import History
from resource_monitor.sample import Details, Sample, TopPrograms
from resource_monitor.storage import Interval, Series
from resource_monitor.ui.formatting import format_time
from resource_monitor.ui.history_view import HistoryView, current_time
from resource_monitor.ui.live_view import LiveView
from resource_monitor.ui.theme import DARK, LIGHT, make_font, make_palette
from resource_monitor.ui.widgets import (
    KeyButton,
    TabButton,
    TabRow,
    make_label,
)
from resource_monitor.workers import ExportThread

TITLE = "Resource Monitor"

# Without a new sample for this long, the window says so.
STALE_AFTER = 5000

_THEME_KEY = "theme"
_GEOMETRY_KEY = "geometry"
_LINE_KEY = "line"
_FOLDER_KEY = "export_folder"

# File types of the save dialog, with the ending of their names.
_FILE_TYPES = {"PDF (*.pdf)": "pdf", "JPEG (*.jpg *.jpeg)": "jpg"}
# How long the window shows a message that is not about a failure.
_MESSAGE_TIME = 10_000
_MARGIN = 12

_LIVE_KEYS = "Left/Right  Move the line in the graphs     Ctrl+Q  Quit"
_HISTORY_KEYS = (
    "Left/Right  Move the line   +/-, wheel  Zoom   Drag  Scroll"
    "   Ctrl+Q  Quit"
)


class MainWindow(QMainWindow):
    """Shows live and past metrics, which others send to its slots.

    The window follows the system's light or dark theme until the user
    chooses one. The theme, the window's size, whether the graphs show a
    line at the mouse, and the folder of the last export are remembered.

    Signals:
        history_requested: The `Interval` that the history needs. The
            answer goes to `show_history` or `show_history_problem`.
    """

    history_requested = Signal(object)

    def __init__(
        self, settings: QSettings, stale_after: int = STALE_AFTER
    ) -> None:
        """Create the window.

        Args:
            settings: Where the user's choices are remembered.
            stale_after: Milliseconds without a sample until the window
                says that the values are old.
        """
        super().__init__()
        self._settings = settings
        self._history = History()
        # What the live page shows, which stays the same while paused.
        self._shown: tuple[Sample, ...] = ()
        self._shown_details: Details | None = None
        self._shown_programs: TopPrograms | None = None
        self._details: Details | None = None
        self._programs: TopPrograms | None = None
        self._has_programs = False
        self._paused = False
        self._stale = False
        self._stale_timer = QTimer(self, singleShot=True, interval=stale_after)
        self._stale_timer.timeout.connect(self._mark_stale)
        self._stale_timer.start()
        # The thread that is saving an export now, if any.
        self._exporting: ExportThread | None = None
        self._message_timer = QTimer(
            self, singleShot=True, interval=_MESSAGE_TIME
        )

        self.setWindowTitle(TITLE)
        self.setFont(make_font())
        self._build()
        self._add_shortcuts()
        self.open_live()

        chosen = settings.value(_THEME_KEY)
        self._chosen = chosen in ("dark", "light")
        hints = QApplication.styleHints()
        if self._chosen:
            self._apply_theme(dark=chosen == "dark")
            self._tell_system()
        else:
            self._follow_system(hints.colorScheme())
        hints.colorSchemeChanged.connect(self._follow_system)

        self._line_enabled = True
        if settings.value(_LINE_KEY) == "off":
            self.toggle_line()

        # Wide enough for the header at the default text size.
        self.setMinimumSize(760, 480)
        self.resize(1120, 700)
        geometry = settings.value(_GEOMETRY_KEY)
        if isinstance(geometry, QByteArray):
            self.restoreGeometry(geometry)

    def add_sample(self, sample: Sample, details: Details) -> None:
        """Remember a new sample, and show it unless paused."""
        self._history.add(sample)
        self._details = details
        self._stale = False
        self._stale_timer.start()
        if not self._paused:
            self._show_samples()
        self._show_status()

    def set_programs(self, top: TopPrograms | None) -> None:
        """Remember the top programs, and show them unless paused."""
        self._programs = top
        self._has_programs = True
        if not self._paused:
            self._show_programs()

    def show_saving_problem(self, problem: str) -> None:
        """Say why history is not being saved, or hide the message.

        Args:
            problem: The reason, or an empty text if saving works.
        """
        self._saving_problem.setText(
            f"History is not being saved. {problem}" if problem else ""
        )
        self._saving_problem.setVisible(bool(problem))

    def show_history(self, interval: Interval, series: Series) -> None:
        """Show the answer to a request of the history."""
        self._past.show_series(interval, series)

    def show_history_problem(self, interval: Interval, problem: str) -> None:
        """Say why the history could not be read."""
        self._past.show_problem(interval, problem)

    def open_live(self) -> None:
        """Show the current values."""
        self._open_page(self._live_page)

    def open_history(self) -> None:
        """Show the past values, up to now."""
        self._open_page(self._past)
        self._past.refresh()

    def switch_page(self) -> None:
        """Open the page that is not open."""
        if self._live_tab.isChecked():
            self.open_history()
        else:
            self.open_live()

    def toggle_pause(self) -> None:
        """Freeze the values, or catch up with the newest ones.

        Samples are still collected while the window is paused.
        """
        self._paused = not self._paused
        self._pause_button.setText("Resume" if self._paused else "Pause")
        if not self._paused:
            self._show_samples()
            if self._has_programs:
                self._show_programs()
        self._show_status()

    def toggle_theme(self) -> None:
        """Switch between dark and light, and remember the choice."""
        self._chosen = True
        self._apply_theme(dark=not self._dark)
        self._settings.setValue(_THEME_KEY, "dark" if self._dark else "light")
        self._tell_system()

    def toggle_line(self) -> None:
        """Turn the line in the graphs on or off, and remember it."""
        self._line_enabled = not self._line_enabled
        self._view.set_line_enabled(self._line_enabled)
        self._past.set_line_enabled(self._line_enabled)
        self._line_button.setText(
            "Hide line" if self._line_enabled else "Show line"
        )
        self._settings.setValue(
            _LINE_KEY, "on" if self._line_enabled else "off"
        )

    def ask_export(self) -> None:
        """Let the user save the graphs of the open page as a file.

        The file shows what the page shows now, also if new samples
        arrive while the user chooses a place. While an export is being
        saved, which the window says, this does nothing.
        """
        if self._exporting is not None:
            return
        self._message_timer.stop()
        self._message.hide()
        report = self._make_report()
        if isinstance(report, str):
            self._show_message(report)
            self._message_timer.start()
            return

        def use_ending(file_type: str) -> None:
            """Complete names with the ending of the chosen type."""
            dialog.setDefaultSuffix(_FILE_TYPES[file_type])

        def export(path: str) -> None:
            """Save the report in the chosen place."""
            self._export(report, Path(path))

        dialog = QFileDialog(self, "Export graphs", self._export_folder())
        dialog.setAcceptMode(QFileDialog.AcceptMode.AcceptSave)
        dialog.setNameFilters(list(_FILE_TYPES))
        use_ending(next(iter(_FILE_TYPES)))
        dialog.filterSelected.connect(use_ending)
        dialog.selectFile(suggest_name(report))
        dialog.fileSelected.connect(export)
        dialog.finished.connect(dialog.deleteLater)
        dialog.open()

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802
        """Finish an export, and remember the window's geometry.

        If the export fails, the window stays open to say so.
        """
        if self._exporting is not None:
            self._exporting.wait()
            if not self._finish_export():
                event.ignore()
                return
        self._settings.setValue(_GEOMETRY_KEY, self.saveGeometry())
        super().closeEvent(event)

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802
        """Arrange the live page for the new width."""
        super().resizeEvent(event)
        # Always leaves room for the scroll bar. Otherwise, the page
        # could change between two arrangements forever.
        bar = self._area.verticalScrollBar().sizeHint().width()
        self._view.fit_width(self.width() - 2 * _MARGIN - bar)

    def _build(self) -> None:
        """Create the header, the two pages, and the key bar."""
        self._live_tab = TabButton("V", "Live")
        self._live_tab.clicked.connect(self.open_live)
        self._history_tab = TabButton("H", "History")
        self._history_tab.clicked.connect(self.open_history)
        self._line_button = KeyButton("L", "Hide line", "Show line")
        self._line_button.clicked.connect(self.toggle_line)
        self._theme_button = KeyButton("T", "Light theme", "Dark theme")
        self._theme_button.clicked.connect(self.toggle_theme)
        self._export_button = KeyButton("E", "Export...")
        self._export_button.clicked.connect(self.ask_export)
        self._pause_button = KeyButton("P", "Pause", "Resume")
        self._pause_button.clicked.connect(self.toggle_pause)
        row = TabRow()
        header = QHBoxLayout(row)
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(8)
        tabs = QHBoxLayout()
        tabs.setSpacing(2)
        for tab in (self._live_tab, self._history_tab):
            tabs.addWidget(tab, 0, Qt.AlignmentFlag.AlignBottom)
        header.addLayout(tabs)
        header.addStretch()
        # First, so that the others stay in place when it is hidden.
        header.addWidget(self._pause_button, 0, Qt.AlignmentFlag.AlignTop)
        header.addWidget(self._line_button, 0, Qt.AlignmentFlag.AlignTop)
        header.addWidget(self._theme_button, 0, Qt.AlignmentFlag.AlignTop)
        header.addWidget(self._export_button, 0, Qt.AlignmentFlag.AlignTop)

        self._saving_problem = make_label(bold=True)
        self._message = make_label(bold=True)
        for label in (self._saving_problem, self._message):
            label.setWordWrap(True)
            # Lets the user copy the path of the file.
            label.setTextInteractionFlags(
                Qt.TextInteractionFlag.TextSelectableByMouse
            )
            label.hide()
        self._message_timer.timeout.connect(self._message.hide)

        self._view = LiveView()
        self._past = HistoryView()
        self._past.requested.connect(self.history_requested)
        self._live_page = self._make_live_page()
        self._pages = QStackedWidget()
        self._pages.addWidget(self._live_page)
        self._pages.addWidget(self._past)
        self._keys = make_label(muted=True)
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(_MARGIN, 8, _MARGIN, 8)
        layout.setSpacing(8)
        layout.addWidget(row)
        layout.addWidget(self._saving_problem)
        layout.addWidget(self._message)
        layout.addWidget(self._pages, 1)
        layout.addWidget(self._keys)
        # Keeps everything in reach on small screens or with large text.
        self._area = QScrollArea()
        self._area.setFrameShape(QScrollArea.Shape.NoFrame)
        self._area.setWidgetResizable(True)
        self._area.setWidget(content)
        self.setCentralWidget(self._area)
        self._pause_key = QShortcut(QKeySequence("P"), self)
        self._pause_key.activated.connect(self.toggle_pause)

    def _make_live_page(self) -> QWidget:
        """Return the live view below its state and the time."""
        self._status = make_label("Starting...", bold=True)
        self._time = make_label(bold=True)
        page = QWidget()
        grid = QGridLayout(page)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(8)
        grid.addWidget(self._status, 0, 0)
        grid.addWidget(self._time, 0, 1, Qt.AlignmentFlag.AlignCenter)
        grid.addWidget(self._view, 1, 0, 1, 3)
        # Equal sides keep the time in the middle.
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(2, 1)
        grid.setRowStretch(1, 1)
        return page

    def _open_page(self, page: QWidget) -> None:
        """Show a page, and what can be done there."""
        is_live = page is self._live_page
        # Only the open page decides when the window has to scroll.
        for other in (self._live_page, self._past):
            policy = (
                QSizePolicy.Policy.Preferred
                if other is page
                else QSizePolicy.Policy.Ignored
            )
            other.setSizePolicy(policy, policy)
        self._pages.setCurrentWidget(page)
        self._live_tab.setChecked(is_live)
        self._history_tab.setChecked(not is_live)
        self._pause_button.setVisible(is_live)
        self._pause_key.setEnabled(is_live)
        self._keys.setText(_LIVE_KEYS if is_live else _HISTORY_KEYS)

    def _move_line(self, steps: int) -> None:
        """Move the line of the page, to the past if positive."""
        if self._live_tab.isChecked():
            self._view.move_cursor(steps)
        else:
            self._past.move_cursor(steps)

    def _add_shortcuts(self) -> None:
        """Connect the keys that work on both pages."""
        for key, action in (
            ("V", self.open_live),
            ("H", self.open_history),
            ("Ctrl+Tab", self.switch_page),
            ("T", self.toggle_theme),
            ("L", self.toggle_line),
            ("E", self.ask_export),
            ("Left", lambda: self._move_line(1)),
            ("Right", lambda: self._move_line(-1)),
            ("Ctrl+Q", self.close),
        ):
            QShortcut(QKeySequence(key), self).activated.connect(action)

    def _make_report(self) -> Report | LiveReport | str:
        """Return what the open page shows, or why it is nothing."""
        if self._live_tab.isChecked():
            if self._shown_details is None:
                return "There is nothing to export before the first sample."
            return make_live_report(
                self._shown,
                self._shown_details,
                self._shown_programs,
                current_time(),
            )
        metrics = self._past.visible_metrics()
        series = self._past.visible_series()
        if not metrics:
            return "There is nothing to export. Show at least one metric."
        if series is None:
            return "This interval has not been read yet. Try again later."
        if not series.points:
            return "There is nothing to export. The interval has no data."
        return Report(
            "Resource usage history",
            self._past.visible_interval(),
            series,
            metrics,
            current_time(),
        )

    def _export_folder(self) -> str:
        """Return the folder of the last export, or the documents."""
        folder = self._settings.value(_FOLDER_KEY)
        if isinstance(folder, str) and Path(folder).is_dir():
            return folder
        return QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.DocumentsLocation
        )

    def _export(self, report: Report | LiveReport, path: Path) -> None:
        """Draw a report, and begin to save it in the background."""
        try:
            page = draw_report(report, path)
        except ValueError as error:
            self._show_export_problem(path, str(error))
            return
        self._exporting = ExportThread(page, path, self)
        self._exporting.finished.connect(self._finish_export)
        self._show_message(f"Exporting to {path}...")
        self._exporting.start()

    def _show_export_problem(self, path: Path, problem: str) -> None:
        """Say why there is no file, and what to do."""
        self._show_message(
            f"The graphs could not be exported to {path}. {problem}\n"
            "If the file is open, close it. Then export again, or choose"
            " another name or folder."
        )

    def _finish_export(self) -> bool:
        """Say whether an export worked, and return it."""
        thread, self._exporting = self._exporting, None
        if thread is None:
            # Closing the window has already waited for the export.
            return True
        thread.deleteLater()
        if thread.problem is not None:
            self._show_export_problem(thread.path, thread.problem)
            return False
        self._settings.setValue(_FOLDER_KEY, str(thread.path.parent))
        self._show_message(f"Exported to {thread.path}")
        self._message_timer.start()
        return True

    def _show_message(self, text: str) -> None:
        """Show a text below the header."""
        self._message.setText(text)
        self._message.show()

    def _show_samples(self) -> None:
        """Show the history, if there is any."""
        if self._details is None:
            return
        samples = self._history.samples()
        self._shown = samples
        self._shown_details = self._details
        self._view.show_samples(samples, self._details)
        self._time.setText(format_time(samples[-1].timestamp))

    def _show_programs(self) -> None:
        """Show the newest top programs."""
        self._shown_programs = self._programs
        self._view.show_programs(self._programs)

    def _show_status(self) -> None:
        """Say whether the values are live, paused, or old."""
        if self._paused:
            text = "Paused"
        elif self._stale:
            text = "No new data"
        elif self._details is None:
            text = "Starting..."
        else:
            text = "Live, last 5 minutes"
        self._status.setText(text)

    def _mark_stale(self) -> None:
        """Say that no sample has arrived for a while."""
        self._stale = True
        self._show_status()

    def _follow_system(self, scheme: Qt.ColorScheme) -> None:
        """Use the system's theme, unless the user has chosen one."""
        if not self._chosen:
            self._apply_theme(dark=scheme == Qt.ColorScheme.Dark)

    def _apply_theme(self, *, dark: bool) -> None:
        """Change all colors, and what the theme button offers."""
        self._dark = dark
        self.setPalette(make_palette(DARK if dark else LIGHT))
        self._theme_button.setText("Light theme" if dark else "Dark theme")

    def _tell_system(self) -> None:
        """Give the title bar the same theme as the window."""
        scheme = Qt.ColorScheme.Dark if self._dark else Qt.ColorScheme.Light
        QApplication.styleHints().setColorScheme(scheme)
