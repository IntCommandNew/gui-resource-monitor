"""Read the system's metrics with psutil."""

import logging
import os
import sys
import time
from collections.abc import Callable, Mapping
from typing import NamedTuple

import psutil

from resource_monitor.sample import Details, Sample

logger = logging.getLogger(__name__)

# psutil raises RuntimeError when the system lacks a data source, for
# example when Windows performance counters are turned off.
_READ_ERRORS = (psutil.Error, OSError, RuntimeError)


class _Increase(NamedTuple):
    """How much a pair of counters grew, and in how many seconds."""

    first: int
    second: int
    seconds: float


class _CounterPairs:
    """Remembers pairs of growing counters to find their increase.

    Each device has its own pair. Comparing devices one by one keeps an
    adapter that appears or disappears from looking like traffic.
    """

    def __init__(self) -> None:
        """Start without any earlier values."""
        self._pairs: Mapping[str, tuple[int, int]] = {}
        self._time = 0.0

    def update(
        self, pairs: Mapping[str, tuple[int, int]]
    ) -> _Increase | None:
        """Store new values and return the increase since the last ones.

        The result is None if there is nothing to compare with, or if a
        counter went down because it was reset.
        """
        now = time.monotonic()
        earlier, seconds = self._pairs, now - self._time
        self._pairs, self._time = pairs, now
        shared = pairs.keys() & earlier.keys()
        if not shared or seconds <= 0:
            return None
        first = [pairs[name][0] - earlier[name][0] for name in shared]
        second = [pairs[name][1] - earlier[name][1] for name in shared]
        if min(first + second) < 0:
            return None
        return _Increase(sum(first), sum(second), seconds)


class Collector:
    """Reads all metrics, and turns growing counters into rates.

    CPU loads and rates describe the time since the previous reading.
    psutil remembers earlier CPU times separately for each thread, so
    create and use a collector in the same thread.
    """

    def __init__(self) -> None:
        """Take the first readings, which later ones are compared with.

        Wait a moment before the first call to `collect`, because CPU
        loads measured over a very short time are not reliable.
        """
        self._failing: set[str] = set()
        self._disk = _CounterPairs()
        self._network = _CounterPairs()
        self._sent_total = 0
        self._received_total = 0
        self._system_drive = _find_system_drive()
        self.collect()

    def collect(self) -> tuple[Sample, Details]:
        """Read every metric once.

        A metric that cannot be read is None and does not affect the
        others. The first failure in a row is logged.
        """
        timestamp = time.time_ns() // 1_000_000
        cpu = self._read("CPU", psutil.cpu_percent)
        cores = self._read(
            "CPU cores", lambda: psutil.cpu_percent(percpu=True)
        )
        memory = self._read("memory", psutil.virtual_memory)
        swap = self._read("page file", psutil.swap_memory)
        space = self._read(
            "disk space", lambda: psutil.disk_usage(self._system_drive)
        )
        disk = self._read("disk activity", self._read_disk)
        network_pairs = self._read("network", _read_network_pairs)
        network = None
        if network_pairs is not None:
            network = self._network.update(network_pairs)
        if network is not None:
            self._sent_total += network.first
            self._received_total += network.second
        battery = self._read("battery", psutil.sensors_battery)
        boot_time = self._read("uptime", psutil.boot_time)

        sample = Sample(
            timestamp=timestamp,
            cpu_percent=cpu,
            memory_percent=memory.percent if memory else None,
            swap_percent=swap.percent if swap else None,
            disk_percent=space.percent if space else None,
            disk_read_rate=disk.first / disk.seconds if disk else None,
            disk_write_rate=disk.second / disk.seconds if disk else None,
            network_sent_rate=(
                network.first / network.seconds if network else None
            ),
            network_received_rate=(
                network.second / network.seconds if network else None
            ),
            battery_percent=_battery_percent(battery),
        )
        has_network = network_pairs is not None
        details = Details(
            core_percents=tuple(cores) if cores else None,
            # Matches the percentage, which counts memory that can be
            # freed at once as available.
            memory_used=memory.total - memory.available if memory else None,
            memory_total=memory.total if memory else None,
            swap_used=swap.used if swap else None,
            swap_total=swap.total if swap else None,
            disk_free=space.free if space else None,
            disk_total=space.total if space else None,
            network_sent_total=self._sent_total if has_network else None,
            network_received_total=(
                self._received_total if has_network else None
            ),
            power_plugged=battery.power_plugged if battery else None,
            uptime=(
                None
                if boot_time is None
                else max(0.0, time.time() - boot_time)
            ),
        )
        return sample, details

    def _read[T](self, name: str, function: Callable[[], T]) -> T | None:
        """Return the function's result, or None if it fails."""
        try:
            value = function()
        except _READ_ERRORS as error:
            if name not in self._failing:
                self._failing.add(name)
                logger.warning("Cannot read %s: %s", name, error)
            return None
        if name in self._failing:
            self._failing.remove(name)
            logger.info("Reading %s works again", name)
        return value

    def _read_disk(self) -> _Increase | None:
        """Return the bytes read and written since the last reading."""
        # Without nowrap, psutil would hide that a counter was reset.
        counters = psutil.disk_io_counters(nowrap=False)
        if counters is None:
            return None
        return self._disk.update(
            {"all disks": (counters.read_bytes, counters.write_bytes)}
        )


def _read_network_pairs() -> dict[str, tuple[int, int]]:
    """Return the bytes sent and received by each network adapter."""
    counters = psutil.net_io_counters(pernic=True, nowrap=False)
    return {
        name: (adapter.bytes_sent, adapter.bytes_recv)
        for name, adapter in counters.items()
    }


def _battery_percent(battery: object | None) -> float | None:
    """Return the battery level, or None if it is not known."""
    percent = getattr(battery, "percent", None)
    # Windows reports 255 when it does not know the level.
    if percent is None or percent > 100:
        return None
    return percent


def _find_system_drive() -> str:
    """Return the root folder of the drive that holds the system."""
    if sys.platform == "win32":
        return os.environ.get("SYSTEMDRIVE", "C:") + "\\"
    return "/"
