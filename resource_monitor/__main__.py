"""Open the window and start monitoring.

Start it with `python -m resource_monitor`.
"""

import logging
import signal
import sys
from collections.abc import Generator
from contextlib import contextmanager
from logging.handlers import RotatingFileHandler
from pathlib import Path
from types import FrameType, TracebackType

from PySide6.QtCore import QLoggingCategory, QSettings, QStandardPaths
from PySide6.QtWidgets import QApplication

from resource_monitor.ui.main_window import TITLE, MainWindow
from resource_monitor.workers import HistoryThread, SamplingThread

DATABASE_NAME = "history.db"
LOG_NAME = "resource_monitor.log"
MAX_LOG_BYTES = 1_000_000

logger = logging.getLogger(__name__)


def data_folder() -> Path:
    """Return the user's folder for the database and the log file."""
    return Path(
        QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.AppLocalDataLocation
        )
    )


@contextmanager
def log_to_file(path: Path) -> Generator[None]:
    """Write log messages and unexpected errors to a file meanwhile.

    If the folder cannot be created, they only go to the terminal.
    """
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        logger.warning("Cannot create the log file: %s", error)
        yield
        return
    handler = RotatingFileHandler(
        path,
        maxBytes=MAX_LOG_BYTES,
        backupCount=1,
        encoding="utf-8",
        delay=True,
    )
    handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    )
    root = logging.getLogger()
    earlier_level, earlier_hook = root.level, sys.excepthook

    def log_error(
        kind: type[BaseException],
        error: BaseException,
        traceback: TracebackType | None,
    ) -> None:
        """Log an error that nothing handled, and also print it."""
        logger.critical(
            "Unexpected error", exc_info=(kind, error, traceback)
        )
        earlier_hook(kind, error, traceback)

    root.addHandler(handler)
    root.setLevel(logging.INFO)
    sys.excepthook = log_error
    try:
        yield
    finally:
        sys.excepthook = earlier_hook
        root.setLevel(earlier_level)
        root.removeHandler(handler)
        handler.close()


def main() -> int:
    """Run the app until its window is closed. Return the exit code."""
    # Qt reads the color profile of each screen, which the app does not
    # use, and complains when the profile's description is unusual.
    QLoggingCategory.setFilterRules("qt.gui.icc.warning=false")
    app = QApplication(sys.argv)
    app.setApplicationName(TITLE)

    def quit_app(signal_number: int, frame: FrameType | None) -> None:
        """Close the app when the user presses Ctrl+C."""
        app.quit()

    # Python handles Ctrl+C at the next sample, at most a second later.
    signal.signal(signal.SIGINT, quit_app)
    settings = QSettings(
        QSettings.Format.IniFormat, QSettings.Scope.UserScope, TITLE, "window"
    )
    folder = data_folder()
    with log_to_file(folder / LOG_NAME):
        window = MainWindow(settings)
        thread = SamplingThread(folder / DATABASE_NAME)
        thread.sampled.connect(window.add_sample)
        thread.programs_updated.connect(window.set_programs)
        thread.saving_changed.connect(window.show_saving_problem)
        history_thread = HistoryThread(folder / DATABASE_NAME)
        window.history_requested.connect(history_thread.request)
        history_thread.loaded.connect(window.show_history)
        history_thread.failed.connect(window.show_history_problem)
        window.show()
        thread.start()
        history_thread.start()
        try:
            return app.exec()
        finally:
            history_thread.stop()
            thread.stop()


if __name__ == "__main__":
    sys.exit(main())
