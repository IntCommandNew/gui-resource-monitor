"""The background thread that reads the metrics."""

import time
from threading import Event

from PySide6.QtCore import QObject, QThread, Signal

from resource_monitor.collector import Collector
from resource_monitor.processes import ProgramTracker

SAMPLE_INTERVAL = 1.0
SAMPLES_PER_PROGRAM_UPDATE = 2


class SamplingThread(QThread):
    """Reads the metrics once per second until it is stopped.

    Signals:
        sampled: A new `Sample` and its `Details`.
        programs_updated: The new `TopPrograms`, or None if the
            processes could not be read. Sent with every second sample.
    """

    sampled = Signal(object, object)
    programs_updated = Signal(object)

    def __init__(self, parent: QObject | None = None) -> None:
        """Prepare the thread. Call `start` to begin sampling."""
        super().__init__(parent)
        self._stopping = Event()

    def run(self) -> None:
        """Take a sample at every interval. Runs in the new thread."""
        # psutil keeps CPU times per thread, so these are created here.
        collector = Collector()
        tracker = ProgramTracker()
        start = time.monotonic()
        interval_number = 0
        sample_count = 0
        while True:
            # Counting from the start keeps small delays from adding up.
            # Intervals that have already passed are skipped.
            passed = int((time.monotonic() - start) / SAMPLE_INTERVAL)
            interval_number = max(interval_number, passed) + 1
            due = start + interval_number * SAMPLE_INTERVAL
            if self._stopping.wait(max(0.0, due - time.monotonic())):
                return
            self.sampled.emit(*collector.collect())
            sample_count += 1
            if sample_count % SAMPLES_PER_PROGRAM_UPDATE == 0:
                self.programs_updated.emit(tracker.update())

    def stop(self) -> None:
        """Stop sampling, and wait until the thread has ended.

        A stopped thread cannot be started again.
        """
        self._stopping.set()
        self.wait()
