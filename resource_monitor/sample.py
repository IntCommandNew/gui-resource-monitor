"""Data classes for the values that the app collects.

A value is None when it could not be read. It is never replaced by
zero, so that missing data can be shown as missing.
"""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Sample:
    """The metrics at one moment, which are kept as history.

    The timestamp is in milliseconds since 1970, in UTC. Rates are in
    bytes per second, and all other values are percentages.
    """

    timestamp: int
    cpu_percent: float | None
    memory_percent: float | None
    swap_percent: float | None
    disk_percent: float | None
    disk_read_rate: float | None
    disk_write_rate: float | None
    network_sent_rate: float | None
    network_received_rate: float | None
    battery_percent: float | None


@dataclass(frozen=True, slots=True)
class Details:
    """Extra values that are shown live but not kept.

    Core loads are percentages, sizes are in bytes, and the uptime is in
    seconds. The network totals count from the start of the app.
    """

    core_percents: tuple[float, ...] | None
    memory_used: int | None
    memory_total: int | None
    swap_used: int | None
    swap_total: int | None
    disk_free: int | None
    disk_total: int | None
    network_sent_total: int | None
    network_received_total: int | None
    power_plugged: bool | None
    uptime: float | None


@dataclass(frozen=True, slots=True)
class ProgramUsage:
    """CPU and memory use of all processes with the same name.

    The CPU use is a percentage of the whole processor, and the memory
    is in bytes. Memory that processes share is counted for each one.
    """

    name: str
    process_count: int
    cpu_percent: float
    memory_bytes: int


@dataclass(frozen=True, slots=True)
class TopPrograms:
    """The programs that use the most CPU and memory, highest first."""

    by_cpu: tuple[ProgramUsage, ...]
    by_memory: tuple[ProgramUsage, ...]
