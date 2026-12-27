"""The background threads for samples, the history, and exports."""

import logging
import sqlite3
import time
from pathlib import Path
from threading import Condition, Event

from PySide6.QtCore import QByteArray, QObject, QThread, Signal
from PySide6.QtGui import QImage

from resource_monitor.collector import Collector
from resource_monitor.export import save_page
from resource_monitor.processes import ProgramTracker
from resource_monitor.sample import Sample
from resource_monitor.storage import (
    SECOND,
    HistoryReader,
    HistoryWriter,
    Interval,
    Series,
)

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


class HistoryThread(QThread):
    """Reads intervals of the history until it is stopped.

    Only the newest request matters. A new one replaces a request that
    is waiting, and ends one that is being read.

    Signals:
        loaded: The requested `Interval` and its `Series`.
        failed: The requested `Interval`, and why it cannot be read.
    """

    loaded = Signal(object, object)
    failed = Signal(object, str)

    def __init__(
        self, database_path: Path, parent: QObject | None = None
    ) -> None:
        """Prepare the thread. Call `start` to begin answering.

        Args:
            database_path: The database that `SamplingThread` fills. It
                does not have to exist yet.
            parent: The Qt object that owns the thread.
        """
        super().__init__(parent)
        self._database_path = database_path
        # Protects the attributes below, which two threads use.
        self._changed = Condition()
        self._waiting: Interval | None = None
        self._reader: HistoryReader | None = None
        self._stopping = False

    def request(self, interval: Interval) -> None:
        """Ask for an interval, instead of any earlier one."""
        with self._changed:
            self._waiting = interval
            self._wake()

    def stop(self) -> None:
        """Stop reading, and wait until the thread has ended.

        A stopped thread cannot be started again.
        """
        with self._changed:
            self._stopping = True
            self._wake()
        self.wait()

    def run(self) -> None:
        """Answer requests until stopped. Runs in the new thread."""
        while (interval := self._next_request()) is not None:
            try:
                series = self._read(interval)
            except (sqlite3.Error, OSError) as error:
                if self._is_outdated():
                    continue
                problem = f"{self._database_path}: {error}"
                logger.error("Cannot read history from %s", problem)
                self.failed.emit(interval, problem)
            else:
                self.loaded.emit(interval, series)

    def _wake(self) -> None:
        """End what the thread is doing. The lock must be held."""
        if self._reader is not None:
            self._reader.interrupt()
        self._changed.notify()

    def _next_request(self) -> Interval | None:
        """Wait for a request. Return None when it is time to stop."""
        with self._changed:
            self._changed.wait_for(
                lambda: self._stopping or self._waiting is not None
            )
            interval, self._waiting = self._waiting, None
            return None if self._stopping else interval

    def _is_outdated(self) -> bool:
        """Return whether nobody needs the current request any more."""
        with self._changed:
            return self._stopping or self._waiting is not None

    def _read(self, interval: Interval) -> Series:
        """Read an interval, which is empty if nothing was ever saved.

        The database is opened each time, which takes little time and
        works again after the file was missing or replaced.
        """
        if not self._database_path.exists():
            return Series(SECOND, ())
        reader = HistoryReader(self._database_path)
        try:
            with self._changed:
                self._reader = reader
            return reader.read(interval.start, interval.end)
        finally:
            with self._changed:
                self._reader = None
            reader.close()


class ExportThread(QThread):
    """Saves one drawn report as a file, then ends.

    When it has finished, `problem` says why the file could not be
    saved, or is None if everything worked. `path` is the file.
    """

    def __init__(
        self,
        page: QByteArray | QImage,
        path: Path,
        parent: QObject | None = None,
    ) -> None:
        """Prepare the thread. Call `start` to begin saving.

        Args:
            page: The result of `draw_report` for the same path.
            path: The new file.
            parent: The Qt object that owns the thread.
        """
        super().__init__(parent)
        self._page = page
        self.path = path
        # Stays like this only after an unexpected error.
        self.problem: str | None = "The export did not finish."

    def run(self) -> None:
        """Save the file. Runs in the new thread."""
        try:
            save_page(self._page, self.path)
        except OSError as error:
            self.problem = str(error)
            logger.warning("Cannot export to %s: %s", self.path, error)
        else:
            self.problem = None
