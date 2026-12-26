"""The background thread that reads and saves the metrics."""

import logging
import sqlite3
import time
from pathlib import Path
from threading import Event

from PySide6.QtCore import QObject, QThread, Signal

from resource_monitor.collector import Collector
from resource_monitor.processes import ProgramTracker
from resource_monitor.sample import Sample
from resource_monitor.storage import HistoryWriter

logger = logging.getLogger(__name__)

SAMPLE_INTERVAL = 1.0
SAMPLES_PER_PROGRAM_UPDATE = 2


class SamplingThread(QThread):
    """Reads and saves the metrics once per second until it is stopped.

    Signals:
        sampled: A new `Sample` and its `Details`.
        programs_updated: The new `TopPrograms`, or None if the
            processes could not be read. Sent with every second sample.
        saving_changed: Why samples cannot be saved, or an empty text
            when saving works again.
    """

    sampled = Signal(object, object)
    programs_updated = Signal(object)
    saving_changed = Signal(str)

    def __init__(
        self, database_path: Path, parent: QObject | None = None
    ) -> None:
        """Prepare the thread. Call `start` to begin sampling.

        Args:
            database_path: Where the samples are saved. The file and its
                folder are created if they do not exist.
            parent: The Qt object that owns the thread.
        """
        super().__init__(parent)
        self._database_path = database_path
        self._writer: HistoryWriter | None = None
        self._saving_problem = ""
        self._stopping = Event()

    def run(self) -> None:
        """Take a sample at every interval. Runs in the new thread."""
        try:
            self._take_samples()
        finally:
            self._close_writer()

    def stop(self) -> None:
        """Stop sampling, and wait until the thread has ended.

        A stopped thread cannot be started again.
        """
        self._stopping.set()
        self.wait()

    def _take_samples(self) -> None:
        """Read, send, and save the metrics until told to stop."""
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
            sample, details = collector.collect()
            self.sampled.emit(sample, details)
            self._save(sample)
            sample_count += 1
            if sample_count % SAMPLES_PER_PROGRAM_UPDATE == 0:
                self.programs_updated.emit(tracker.update())

    def _save(self, sample: Sample) -> None:
        """Save a sample, and report when saving fails or recovers.

        After a failure, the next sample opens the database again.
        """
        problem = ""
        try:
            if self._writer is None:
                self._writer = HistoryWriter(self._database_path)
            self._writer.add(sample)
        except (sqlite3.Error, OSError) as error:
            problem = f"{self._database_path}: {error}"
            self._close_writer()
        if problem == self._saving_problem:
            return
        self._saving_problem = problem
        if problem:
            logger.error("Cannot save samples in %s", problem)
        else:
            logger.info("Saving samples works again")
        self.saving_changed.emit(problem)

    def _close_writer(self) -> None:
        """Close the database, if it is open."""
        if self._writer is not None:
            self._writer.close()
            self._writer = None
