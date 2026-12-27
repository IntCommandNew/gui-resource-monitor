"""Tests for finding the programs that use the most resources."""

import ctypes
import struct
import sys
from types import SimpleNamespace

import psutil
import pytest

from resource_monitor import processes
from resource_monitor.processes import (
    ProcessReading,
    ProgramTracker,
    read_processes,
)
from resource_monitor.sample import ProgramUsage, TopPrograms

STATUS_SUCCESS = 0
STATUS_BUFFER_TOO_SMALL = 0xC0000004
STATUS_ACCESS_DENIED = 0xC0000022

# Size of a record from 64-bit Windows, up to the values that are read.
RECORD_SIZE = 0x98


class FakeProcesses:
    """A process list and clock that tests can change."""

    def __init__(self) -> None:
        """Start without any processes."""
        self.clock = 100.0
        self.current: list[ProcessReading] = []
        self.error: Exception | None = None

    def read(self) -> list[ProcessReading]:
        """Return the current list, or raise the error if set."""
        if self.error is not None:
            raise self.error
        return self.current


class FakeWindows:
    """Stands in for the Windows call that lists the processes."""

    def __init__(self) -> None:
        """Start with only the idle process."""
        self.status = STATUS_SUCCESS
        self.needed = 0
        self.records = [make_record(0, 0, 999, 999, 8)]
        self.names = [""]
        self.buffer_sizes: list[int] = []

    def query(
        self, buffer: ctypes.Array[ctypes.c_char]
    ) -> tuple[int, int]:
        """Fill the buffer, or return the status of the failure."""
        self.buffer_sizes.append(len(buffer))
        if self.status != STATUS_SUCCESS:
            return self.status, self.needed
        if len(buffer) < self.needed:
            return STATUS_BUFFER_TOO_SMALL, self.needed
        address = ctypes.addressof(buffer)
        offset = 0
        for index, record in enumerate(self.records):
            name = self.names[index].encode("utf-16-le")
            size = (RECORD_SIZE + len(name) + 7) // 8 * 8
            is_last = index == len(self.records) - 1
            start = offset + RECORD_SIZE
            struct.pack_into("<I", record, 0x00, 0 if is_last else size)
            struct.pack_into("<H", record, 0x38, len(name))
            struct.pack_into("<Q", record, 0x40, address + start)
            data = bytes(record) + name
            ctypes.memmove(address + offset, data, len(data))
            offset += size
        return STATUS_SUCCESS, self.needed

    def add(self, name: str, record: bytearray) -> None:
        """Add a process to the end of the list."""
        self.names.append(name)
        self.records.append(record)


def make_record(
    process_id: int, created: int, user: int, kernel: int, memory: int
) -> bytearray:
    """Return a process record at the offsets that Windows uses."""
    record = bytearray(RECORD_SIZE)
    struct.pack_into("<qqq", record, 0x20, created, user, kernel)
    struct.pack_into("<Q", record, 0x50, process_id)
    struct.pack_into("<Q", record, 0x90, memory)
    return record


@pytest.fixture
def fake(monkeypatch: pytest.MonkeyPatch) -> FakeProcesses:
    """Replace the process list and clock, on a 4-core computer."""
    fake = FakeProcesses()
    monkeypatch.setattr(processes, "read_processes", fake.read)
    monkeypatch.setattr(psutil, "cpu_count", lambda: 4)
    monkeypatch.setattr(
        processes, "time", SimpleNamespace(monotonic=lambda: fake.clock)
    )
    return fake


@pytest.fixture
def windows(monkeypatch: pytest.MonkeyPatch) -> FakeWindows:
    """Pretend to run on Windows, with a replaced Windows call."""
    fake = FakeWindows()
    monkeypatch.setattr(processes, "sys", SimpleNamespace(platform="win32"))
    monkeypatch.setattr(processes, "_query_processes", fake.query)
    return fake


def process(
    process_id: int,
    name: str,
    cpu_seconds: float = 0.0,
    memory_bytes: int = 0,
    created: float = 1.0,
) -> ProcessReading:
    """Return a process with default values."""
    return ProcessReading(
        process_id, created, name, cpu_seconds, memory_bytes
    )


def update(tracker: ProgramTracker) -> TopPrograms:
    """Return the top programs, which must be available."""
    top = tracker.update()
    assert top is not None
    return top


def names(programs: tuple[ProgramUsage, ...]) -> list[str]:
    """Return the names of the programs, in the same order."""
    return [program.name for program in programs]


def make_psutil_process(**changes: object) -> SimpleNamespace:
    """Return a process as psutil's `process_iter` gives it."""
    info: dict[str, object] = {
        "name": "app",
        "create_time": 5.0,
        "cpu_times": SimpleNamespace(user=1.0, system=2.0),
        "memory_info": SimpleNamespace(rss=300),
    }
    return SimpleNamespace(pid=7, info=info | changes)


def find_own_process(readings: list[ProcessReading]) -> ProcessReading:
    """Return the reading of the process that runs the tests."""
    own_id = psutil.Process().pid
    (own,) = [p for p in readings if p.process_id == own_id]
    return own


class TestProgramTracker:
    """Tests for `ProgramTracker`."""

    def test_given_one_busy_core_of_four_when_updating_then_uses_quarter(
        self, fake: FakeProcesses
    ) -> None:
        """CPU use is a share of the whole processor."""
        fake.current = [process(1, "busy", 50.0)]
        tracker = ProgramTracker()
        fake.clock += 2
        fake.current = [process(1, "busy", 52.0)]

        top = update(tracker)

        assert top.by_cpu[0].cpu_percent == 25.0

    def test_given_same_name_when_updating_then_processes_are_added_up(
        self, fake: FakeProcesses
    ) -> None:
        """A program's processes count as one."""
        fake.current = [process(1, "web", 1.0), process(2, "web", 1.0)]
        tracker = ProgramTracker()
        fake.clock += 1
        fake.current = [
            process(1, "web", 2.0, 100),
            process(2, "web", 2.0, 50),
        ]

        top = update(tracker)

        assert top.by_memory == (ProgramUsage("web", 2, 50.0, 150),)

    def test_given_many_programs_when_updating_then_each_list_has_top_five(
        self, fake: FakeProcesses
    ) -> None:
        """CPU and memory are ranked separately, from high to low."""
        tracker = ProgramTracker()
        fake.clock += 100
        fake.current = [
            process(n, f"p{n}", cpu_seconds=n, memory_bytes=100 - n)
            for n in range(1, 9)
        ]

        top = update(tracker)

        assert names(top.by_cpu) == ["p8", "p7", "p6", "p5", "p4"]
        assert names(top.by_memory) == ["p1", "p2", "p3", "p4", "p5"]

    def test_given_reused_process_id_when_updating_then_it_is_new(
        self, fake: FakeProcesses
    ) -> None:
        """A new process is not compared with the old one of that ID."""
        fake.current = [process(1, "old", 3.0, created=1)]
        tracker = ProgramTracker()
        fake.clock += 1
        fake.current = [process(1, "new", 4.0, created=2)]

        top = update(tracker)

        assert top.by_cpu[0].cpu_percent == 100.0

    def test_given_new_process_when_updating_then_counts_from_its_start(
        self, fake: FakeProcesses
    ) -> None:
        """A process that just started shows the CPU time it used."""
        tracker = ProgramTracker()
        fake.clock += 1
        fake.current = [process(1, "new", 0.4)]

        top = update(tracker)

        assert top.by_cpu[0].cpu_percent == pytest.approx(10.0)

    @pytest.mark.parametrize(
        ("cpu_seconds", "expected"), [(9.1, 100.0), (4.9, 0.0)]
    )
    def test_given_timing_error_when_updating_then_cpu_use_is_possible(
        self, fake: FakeProcesses, cpu_seconds: float, expected: float
    ) -> None:
        """CPU use stays between 0 and 100 percent."""
        fake.current = [process(1, "app", 5.0)]
        tracker = ProgramTracker()
        fake.clock += 1
        fake.current = [process(1, "app", cpu_seconds)]

        top = update(tracker)

        assert top.by_cpu[0].cpu_percent == expected

    def test_given_no_time_passed_when_updating_then_returns_none(
        self, fake: FakeProcesses
    ) -> None:
        """Two readings at the same moment do not divide by zero."""
        tracker = ProgramTracker()

        top = tracker.update()

        assert top is None

    @pytest.mark.parametrize(
        "error", [OSError("no"), psutil.AccessDenied()]
    )
    def test_given_lasting_failure_when_updating_then_logs_once(
        self,
        fake: FakeProcesses,
        caplog: pytest.LogCaptureFixture,
        error: Exception,
    ) -> None:
        """There is no result, and the log does not repeat it."""
        tracker = ProgramTracker()
        fake.clock += 1
        fake.error = error

        results = [tracker.update(), tracker.update()]

        assert results == [None, None]
        assert len(caplog.records) == 1

    def test_given_ended_failure_when_updating_then_covers_the_gap(
        self, fake: FakeProcesses
    ) -> None:
        """CPU use counts from the last reading that worked."""
        fake.current = [process(1, "app", 0.0)]
        tracker = ProgramTracker()
        fake.error = OSError("no")
        fake.clock += 1
        tracker.update()
        fake.error = None
        fake.clock += 3
        fake.current = [process(1, "app", 8.0)]

        top = update(tracker)

        assert top.by_cpu[0].cpu_percent == 50.0

    def test_given_failed_start_when_updating_then_only_sets_baseline(
        self, fake: FakeProcesses
    ) -> None:
        """The first success has nothing to compare with."""
        fake.error = OSError("no")
        tracker = ProgramTracker()
        fake.error = None
        fake.clock += 1

        top = tracker.update()

        assert top is None

    def test_given_baseline_after_failed_start_when_updating_then_works(
        self, fake: FakeProcesses
    ) -> None:
        """The second success after a failed start has a result."""
        fake.error = OSError("no")
        tracker = ProgramTracker()
        fake.error = None
        fake.clock += 1
        tracker.update()
        fake.clock += 1

        top = tracker.update()

        assert top == TopPrograms(by_cpu=(), by_memory=())


class TestReadProcesses:
    """Tests for `read_processes`."""

    def test_given_windows_records_when_reading_then_converts_them(
        self, windows: FakeWindows
    ) -> None:
        """Records become readings, without the idle process."""
        windows.add("System", make_record(4, 0, 0, 5_000_000, 100))
        windows.add(
            "caf\u00e9.exe", make_record(8, 77, 10_000_000, 20_000_000, 200)
        )

        readings = read_processes()

        assert readings == [
            ProcessReading(4, 0, "System", 0.5, 100),
            ProcessReading(8, 77, "caf\u00e9.exe", 3.0, 200),
        ]

    def test_given_long_process_list_when_reading_then_enlarges_buffer(
        self, windows: FakeWindows
    ) -> None:
        """A buffer that is too small grows to more than was needed."""
        windows.add("System", make_record(4, 0, 0, 0, 0))
        windows.needed = 3 * 1024 * 1024

        readings = read_processes()

        assert len(readings) == 1
        assert len(windows.buffer_sizes) == 2
        assert windows.buffer_sizes[1] > windows.needed

    @pytest.mark.parametrize(
        ("status", "attempts"),
        [(STATUS_BUFFER_TOO_SMALL, 5), (STATUS_ACCESS_DENIED, 1)],
    )
    def test_given_failing_windows_call_when_reading_then_raises_error(
        self, windows: FakeWindows, status: int, attempts: int
    ) -> None:
        """The call gives up instead of trying forever."""
        windows.status = status

        with pytest.raises(OSError, match=f"{status:#010x}"):
            read_processes()

        assert len(windows.buffer_sizes) == attempts

    def test_given_other_system_when_reading_then_uses_psutil(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Processes that psutil may not read are left out."""
        found = [
            make_psutil_process(),
            make_psutil_process(memory_info=None),
            make_psutil_process(cpu_times=None),
        ]

        def process_iter(attrs: list[str]) -> list[SimpleNamespace]:
            """Return the prepared processes."""
            return found

        monkeypatch.setattr(psutil, "process_iter", process_iter)
        monkeypatch.setattr(
            processes, "sys", SimpleNamespace(platform="linux")
        )

        readings = read_processes()

        assert readings == [ProcessReading(7, 5.0, "app", 3.0, 300)]

    def test_given_real_system_when_reading_then_finds_this_process(
        self,
    ) -> None:
        """The real list agrees with what psutil says."""
        expected = psutil.Process()

        own = find_own_process(read_processes())

        assert own.name == expected.name()
        assert own.cpu_seconds > 0
        assert own.memory_bytes == pytest.approx(
            expected.memory_info().rss, rel=0.2
        )

    @pytest.mark.skipif(sys.platform != "win32", reason="needs Windows")
    def test_given_real_windows_when_reading_then_creation_time_matches(
        self,
    ) -> None:
        """The creation time is read from the right place."""
        seconds_from_1601_to_1970 = 11_644_473_600
        expected = psutil.Process().create_time()

        own = find_own_process(read_processes())

        created = own.created / 10_000_000 - seconds_from_1601_to_1970
        assert created == pytest.approx(expected, abs=0.01)
