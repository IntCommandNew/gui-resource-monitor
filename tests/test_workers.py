"""Tests for the sampling thread."""

import pytest
from pytestqt.qtbot import QtBot

from resource_monitor import workers
from resource_monitor.sample import Details, Sample, TopPrograms
from resource_monitor.workers import SamplingThread
from tests.samples import DETAILS, TOP, make_sample

SAMPLE = make_sample()


class FakeRun:
    """A clock, stop signal, and data source that never really wait."""

    def __init__(self) -> None:
        """Start the clock at zero."""
        self.clock = 0.0
        self.stop_at = 4.5
        self.sample_times: list[float] = []
        self.program_times: list[float] = []
        self.reading_times: list[float] = []

    def monotonic(self) -> float:
        """Return the time of the fake clock."""
        return self.clock

    def wait(self, seconds: float) -> bool:
        """Move the clock, and return whether the time is up."""
        assert seconds >= 0
        self.clock += seconds
        return self.clock > self.stop_at

    def collect(self) -> tuple[Sample, Details]:
        """Return a sample, and take the time set for the reading."""
        self.sample_times.append(self.clock)
        if self.reading_times:
            self.clock += self.reading_times.pop(0)
        return SAMPLE, DETAILS

    def update(self) -> TopPrograms:
        """Return the top programs."""
        self.program_times.append(self.clock)
        return TOP


@pytest.fixture
def fake(monkeypatch: pytest.MonkeyPatch) -> FakeRun:
    """Connect the thread's work to a fake clock and data source."""
    run = FakeRun()
    monkeypatch.setattr(workers, "Collector", lambda: run)
    monkeypatch.setattr(workers, "ProgramTracker", lambda: run)
    monkeypatch.setattr(workers, "Event", lambda: run)
    monkeypatch.setattr(workers, "time", run)
    return run


class TestSamplingThread:
    """Tests for `SamplingThread`."""

    def test_given_start_when_running_then_samples_every_second(
        self, fake: FakeRun
    ) -> None:
        """Samples are taken every second, programs every two."""
        SamplingThread().run()

        assert fake.sample_times == [1, 2, 3, 4]
        assert fake.program_times == [2, 4]

    def test_given_slow_readings_when_running_then_samples_stay_on_time(
        self, fake: FakeRun
    ) -> None:
        """Samples stay on whole seconds although readings take time."""
        fake.reading_times = [0.25] * 4

        SamplingThread().run()

        assert fake.sample_times == pytest.approx([1, 2, 3, 4])

    def test_given_long_delay_when_running_then_skips_missed_intervals(
        self, fake: FakeRun
    ) -> None:
        """After a long delay, the thread does not rush to catch up."""
        fake.stop_at = 6.5
        fake.reading_times = [3.5]

        SamplingThread().run()

        assert fake.sample_times == [1, 5, 6]

    def test_given_receivers_when_running_then_sends_all_values(
        self, fake: FakeRun
    ) -> None:
        """The signals carry the sample, the details, and programs."""
        received: list[object] = []

        def receive(sample: Sample, details: Details) -> None:
            received.append((sample, details))

        thread = SamplingThread()
        thread.sampled.connect(receive)
        thread.programs_updated.connect(received.append)
        fake.stop_at = 2.5

        thread.run()

        assert received == [(SAMPLE, DETAILS), (SAMPLE, DETAILS), TOP]

    def test_given_running_thread_when_stopping_then_it_ends_at_once(
        self, qtbot: QtBot, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A real thread sends real samples and stops when told to."""
        monkeypatch.setattr(workers, "SAMPLE_INTERVAL", 0.05)
        thread = SamplingThread()

        with qtbot.waitSignal(thread.programs_updated, timeout=10_000):
            thread.start()
        monkeypatch.setattr(workers, "SAMPLE_INTERVAL", 60.0)
        thread.stop()

        assert thread.isFinished()
