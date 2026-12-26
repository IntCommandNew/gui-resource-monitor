"""Find the programs that use the most CPU and memory."""

import ctypes
import logging
import sys
import time
from collections import defaultdict
from typing import NamedTuple

import psutil

from resource_monitor.sample import ProgramUsage, TopPrograms

logger = logging.getLogger(__name__)

TOP_COUNT = 5

_SYSTEM_PROCESS_INFORMATION = 5
_STATUS_INFO_LENGTH_MISMATCH = 0xC0000004
_FIRST_BUFFER_SIZE = 1024 * 1024
_BUFFER_MARGIN = 64 * 1024
_MAX_ATTEMPTS = 5
_IDLE_PROCESS_ID = 0
_TICKS_PER_SECOND = 10_000_000


class ProcessReading(NamedTuple):
    """One process at the moment it was read.

    The creation time only tells apart processes that had the same ID,
    so its unit depends on the system.
    """

    process_id: int
    created: float
    name: str
    cpu_seconds: float
    memory_bytes: int


class _UnicodeString(ctypes.Structure):
    """The Windows structure UNICODE_STRING. Lengths are in bytes."""

    _fields_ = (
        ("length", ctypes.c_uint16),
        ("maximum_length", ctypes.c_uint16),
        ("buffer", ctypes.c_void_p),
    )


class _ProcessRecord(ctypes.Structure):
    """The start of the Windows structure SYSTEM_PROCESS_INFORMATION."""

    _fields_ = (
        ("next_entry_offset", ctypes.c_uint32),
        ("number_of_threads", ctypes.c_uint32),
        ("reserved", ctypes.c_uint64 * 3),
        ("create_time", ctypes.c_int64),
        ("user_time", ctypes.c_int64),
        ("kernel_time", ctypes.c_int64),
        ("image_name", _UnicodeString),
        ("base_priority", ctypes.c_int32),
        ("process_id", ctypes.c_size_t),
        ("parent_process_id", ctypes.c_size_t),
        ("handle_count", ctypes.c_uint32),
        ("session_id", ctypes.c_uint32),
        ("unique_process_key", ctypes.c_size_t),
        ("peak_virtual_size", ctypes.c_size_t),
        ("virtual_size", ctypes.c_size_t),
        ("page_fault_count", ctypes.c_uint32),
        ("peak_working_set_size", ctypes.c_size_t),
        ("working_set_size", ctypes.c_size_t),
    )


class ProgramTracker:
    """Ranks programs by the CPU and memory they use."""

    def __init__(self) -> None:
        """Take the first reading, to compare the next one with."""
        self._cpu_count = psutil.cpu_count() or 1
        self._failing = False
        self._cpu_seconds: dict[tuple[int, float], float] | None = None
        self._time = 0.0
        self.update()

    def update(self) -> TopPrograms | None:
        """Read all processes and return the top programs.

        CPU use covers the time since the last successful reading.

        Returns:
            The top programs, or None if the processes cannot be read or
            there is no earlier reading to compare with.
        """
        now = time.monotonic()
        try:
            processes = read_processes()
        except (psutil.Error, OSError) as error:
            if not self._failing:
                logger.warning("Cannot read the processes: %s", error)
            self._failing = True
            return None
        self._failing = False

        earlier, seconds = self._cpu_seconds, now - self._time
        self._time = now
        self._cpu_seconds = {
            (process.process_id, process.created): process.cpu_seconds
            for process in processes
        }
        if earlier is None or seconds <= 0:
            return None
        programs = _add_up(processes, earlier, seconds * self._cpu_count)
        return TopPrograms(
            by_cpu=tuple(
                sorted(programs, key=lambda p: (-p.cpu_percent, p.name))
            )[:TOP_COUNT],
            by_memory=tuple(
                sorted(programs, key=lambda p: (-p.memory_bytes, p.name))
            )[:TOP_COUNT],
        )


def read_processes() -> list[ProcessReading]:
    """Return all processes that can be read, without the idle process.

    Raises:
        OSError: If Windows does not return the list of processes.
        psutil.Error: If psutil cannot list the processes.
    """
    if sys.platform == "win32":
        return _read_with_windows()
    return _read_with_psutil()


def _add_up(
    processes: list[ProcessReading],
    earlier: dict[tuple[int, float], float],
    available_seconds: float,
) -> list[ProgramUsage]:
    """Combine the processes that have the same name.

    Args:
        processes: The current processes.
        earlier: CPU seconds of each process at the last reading, by
            process ID and creation time.
        available_seconds: CPU time that all cores together offered
            since then.
    """
    groups: defaultdict[str, list[ProcessReading]] = defaultdict(list)
    for process in processes:
        groups[process.name].append(process)
    programs: list[ProgramUsage] = []
    for name, group in groups.items():
        # A process that is not in the last reading started after it, so
        # all of its CPU time is new.
        used = sum(
            max(
                0.0,
                process.cpu_seconds
                - earlier.get((process.process_id, process.created), 0.0),
            )
            for process in group
        )
        programs.append(
            ProgramUsage(
                name=name,
                process_count=len(group),
                cpu_percent=min(100.0, 100 * used / available_seconds),
                memory_bytes=sum(p.memory_bytes for p in group),
            )
        )
    return programs


def _read_with_psutil() -> list[ProcessReading]:
    """Return the processes that psutil is allowed to read."""
    readings: list[ProcessReading] = []
    fields = ["name", "create_time", "cpu_times", "memory_info"]
    for process in psutil.process_iter(fields):
        info = process.info
        # psutil sets the values that it may not read to None.
        if any(info[field] is None for field in fields):
            continue
        times = info["cpu_times"]
        readings.append(
            ProcessReading(
                process_id=process.pid,
                created=info["create_time"],
                name=info["name"],
                cpu_seconds=times.user + times.system,
                memory_bytes=info["memory_info"].rss,
            )
        )
    return readings


def _read_with_windows() -> list[ProcessReading]:
    """Return all processes with a single call to Windows.

    psutil needs a separate, slow request for each protected process.
    """
    size = _FIRST_BUFFER_SIZE
    status = _STATUS_INFO_LENGTH_MISMATCH
    for _ in range(_MAX_ATTEMPTS):
        buffer = ctypes.create_string_buffer(size)
        status, needed = _query_processes(buffer)
        if status == 0:
            return _parse_records(buffer)
        if status != _STATUS_INFO_LENGTH_MISMATCH:
            break
        # The list can grow before the next attempt.
        size = max(size, needed) + _BUFFER_MARGIN
    msg = f"NtQuerySystemInformation failed with status {status:#010x}"
    raise OSError(msg)


def _query_processes(buffer: ctypes.Array[ctypes.c_char]) -> tuple[int, int]:
    """Let Windows fill the buffer with one record for each process.

    Returns:
        The status, which is 0 for success, and the size needed.
    """
    needed = ctypes.c_uint32()
    status = ctypes.WinDLL("ntdll").NtQuerySystemInformation(
        _SYSTEM_PROCESS_INFORMATION,
        buffer,
        ctypes.c_uint32(len(buffer)),
        ctypes.byref(needed),
    )
    # ctypes returns a signed number, but status codes are unsigned.
    return status & 0xFFFFFFFF, needed.value


def _parse_records(
    buffer: ctypes.Array[ctypes.c_char],
) -> list[ProcessReading]:
    """Return the processes in a buffer that Windows has filled."""
    readings: list[ProcessReading] = []
    offset = 0
    while True:
        record = _ProcessRecord.from_buffer(buffer, offset)
        if record.process_id != _IDLE_PROCESS_ID:
            name = record.image_name
            readings.append(
                ProcessReading(
                    process_id=record.process_id,
                    created=record.create_time,
                    name=ctypes.string_at(name.buffer, name.length).decode(
                        "utf-16-le", errors="replace"
                    ),
                    cpu_seconds=(record.user_time + record.kernel_time)
                    / _TICKS_PER_SECOND,
                    memory_bytes=record.working_set_size,
                )
            )
        if record.next_entry_offset == 0:
            return readings
        offset += record.next_entry_offset
