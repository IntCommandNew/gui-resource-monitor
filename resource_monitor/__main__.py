"""Open the window and start monitoring.

Start it with `python -m resource_monitor`.
"""

import signal
import sys
from types import FrameType

from PySide6.QtCore import QLoggingCategory, QSettings
from PySide6.QtWidgets import QApplication

from resource_monitor.ui.main_window import TITLE, MainWindow
from resource_monitor.workers import SamplingThread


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
    window = MainWindow(settings)
    thread = SamplingThread()
    thread.sampled.connect(window.add_sample)
    thread.programs_updated.connect(window.set_programs)
    window.show()
    thread.start()
    try:
        return app.exec()
    finally:
        thread.stop()


if __name__ == "__main__":
    sys.exit(main())
