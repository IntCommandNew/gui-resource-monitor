"""Tests for reading the system's metrics."""

import logging
from collections.abc import Callable
from dataclasses import fields
from types import SimpleNamespace

import psutil
import pytest

from resource_monitor import collector as collector_module
from resource_monitor.collector import Collector
from resource_monitor.sample import Details, Sample

NOW = 1_800_000_000


class FakeSystem:
    """Fixed values that stand in for psutil and the clock.

    Tests change the public attributes to simulate a changing system.
    """

    def __init__(self) -> None:
        """Set up a computer with a battery and one adapter."""
        self.clock = 100.0
        self.disk: tuple[int, int] | None = (1000, 2000)
        self.network = {"wifi": (10, 20)}
        self.battery: SimpleNamespace | None = SimpleNamespace(
            percent=80, power_plugged=True
        )
        self.boot_time = NOW - 3600.0
        self.disk_usage_paths: list[str] = []

    def cpu_percent(self, percpu: bool = False) -> float | list[float]:
        """Return the load of the processor or of each core."""
        return [10.0, 40.0] if percpu else 25.0

    def disk_usage(self, path: str) -> SimpleNamespace:
        """Return the space on a drive, and remember which one."""
        self.disk_usage_paths.append(path)
        return SimpleNamespace(percent=70.0, free=300, total=1000)

    def disk_io_counters(self, nowrap: bool) -> SimpleNamespace | None:
        """Return the disk counters."""
        assert not nowrap
        if self.disk is None:
            return None
        return SimpleNamespace(
            read_bytes=self.disk[0], write_bytes=self.disk[1]
        )

    def net_io_counters(
        self, pernic: bool, nowrap: bool
    ) -> dict[str, SimpleNamespace]:
        """Return the counters of each network adapter."""
        assert pernic
        assert not nowrap
        return {
            name: SimpleNamespace(bytes_sent=sent, bytes_recv=received)
            for name, (sent, received) in self.network.items()
        }


@pytest.fixture
def system(monkeypatch: pytest.MonkeyPatch) -> FakeSystem:
    """Replace psutil and the clock with fixed values."""
    fake = FakeSystem()
    replacements = {
        "cpu_percent": fake.cpu_percent,
        "virtual_memory": lambda: SimpleNamespace(
            percent=60.0, total=1000, available=400, used=550
        ),
        "swap_memory": lambda: SimpleNamespace(
            percent=5.0, used=50, total=1000
        ),
        "disk_usage": fake.disk_usage,
        "disk_io_counters": fake.disk_io_counters,
        "net_io_counters": fake.net_io_counters,
        "sensors_battery": lambda: fake.battery,
        "boot_time": lambda: fake.boot_time,
    }
    for name, function in replacements.items():
        monkeypatch.setattr(psutil, name, function, raising=False)
    monkeypatch.setattr(
        collector_module,
        "time",
        SimpleNamespace(
            monotonic=lambda: fake.clock,
            time=lambda: float(NOW),
            time_ns=lambda: NOW * 1_000_000_000,
        ),
    )
    return fake


def fail(error: Exception) -> Callable[..., None]:
    """Return a function that always raises the error."""

    def function(*args: object, **kwargs: object) -> None:
        """Raise the error, whatever the arguments are."""
        raise error

    return function


def missing_fields(values: Sample | Details) -> set[str]:
    """Return the names of the fields that have no value."""
    return {
        field.name
        for field in fields(values)
        if getattr(values, field.name) is None
    }


class TestCollector:
    """Tests for `Collector`."""

    def test_given_readable_metrics_when_collecting_then_fills_sample(
        self, system: FakeSystem
    ) -> None:
        """Values that need no comparison are copied to the sample."""
        collector = Collector()

        sample, _ = collector.collect()

        assert sample.timestamp == NOW * 1000
        assert sample.cpu_percent == 25.0
        assert sample.memory_percent == 60.0
        assert sample.swap_percent == 5.0
        assert sample.disk_percent == 70.0
        assert sample.battery_percent == 80

    def test_given_readable_metrics_when_collecting_then_fills_details(
        self, system: FakeSystem
    ) -> None:
        """The extra values are copied to the details."""
        collector = Collector()

        _, details = collector.collect()

        assert details.core_percents == (10.0, 40.0)
        assert (details.memory_used, details.memory_total) == (600, 1000)
        assert (details.swap_used, details.swap_total) == (50, 1000)
        assert (details.disk_free, details.disk_total) == (300, 1000)
        assert details.power_plugged is True
        assert details.uptime == 3600.0

    def test_given_two_seconds_passed_when_collecting_then_halves_rates(
        self, system: FakeSystem
    ) -> None:
        """Rates are per second, whatever time passed."""
        collector = Collector()
        system.clock += 2
        system.disk = (1500, 2100)
        system.network = {"wifi": (30, 420)}

        sample, _ = collector.collect()

        assert (sample.disk_read_rate, sample.disk_write_rate) == (250, 50)
        assert sample.network_sent_rate == 10
        assert sample.network_received_rate == 200

    def test_given_no_activity_when_collecting_then_rates_are_zero(
        self, system: FakeSystem
    ) -> None:
        """An idle disk or network is zero, not missing."""
        collector = Collector()
        system.clock += 1

        sample, _ = collector.collect()

        assert (sample.disk_read_rate, sample.disk_write_rate) == (0, 0)
        assert sample.network_sent_rate == 0
        assert sample.network_received_rate == 0

    def test_given_no_time_passed_when_collecting_then_has_no_rates(
        self, system: FakeSystem
    ) -> None:
        """Two readings at the same moment do not divide by zero."""
        collector = Collector()

        sample, _ = collector.collect()

        assert sample.disk_read_rate is None
        assert sample.network_sent_rate is None

    @pytest.mark.parametrize("after_reset", [(5, 3000), (3000, 5)])
    def test_given_reset_counter_when_collecting_then_has_no_rate(
        self, system: FakeSystem, after_reset: tuple[int, int]
    ) -> None:
        """A sample that spans a reset has no rate."""
        collector = Collector()
        system.clock += 1
        system.disk = after_reset

        sample, _ = collector.collect()

        assert sample.disk_read_rate is None
        assert sample.disk_write_rate is None

    def test_given_earlier_reset_when_collecting_then_has_rates_again(
        self, system: FakeSystem
    ) -> None:
        """Only the sample that spans the reset is affected."""
        collector = Collector()
        system.clock += 1
        system.disk = (5, 5)
        collector.collect()
        system.clock += 1
        system.disk = (12, 13)

        sample, _ = collector.collect()

        assert (sample.disk_read_rate, sample.disk_write_rate) == (7, 8)

    def test_given_new_adapter_when_collecting_then_it_is_not_traffic(
        self, system: FakeSystem
    ) -> None:
        """What an adapter counted before it appeared is left out."""
        collector = Collector()
        system.clock += 1
        system.network = {"wifi": (11, 22), "vpn": (10**9, 10**9)}

        sample, _ = collector.collect()

        assert sample.network_sent_rate == 1
        assert sample.network_received_rate == 2

    def test_given_removed_adapter_when_collecting_then_others_count(
        self, system: FakeSystem
    ) -> None:
        """An adapter that disappears does not hide the others."""
        system.network = {"wifi": (10, 20), "vpn": (10**9, 10**9)}
        collector = Collector()
        system.clock += 1
        system.network = {"wifi": (13, 24)}

        sample, _ = collector.collect()

        assert sample.network_sent_rate == 3
        assert sample.network_received_rate == 4

    def test_given_no_new_traffic_when_collecting_then_totals_are_zero(
        self, system: FakeSystem
    ) -> None:
        """Totals leave out traffic from before the start."""
        collector = Collector()

        _, details = collector.collect()

        assert details.network_sent_total == 0
        assert details.network_received_total == 0

    def test_given_earlier_traffic_when_collecting_then_totals_add_up(
        self, system: FakeSystem
    ) -> None:
        """Totals include the traffic of every reading."""
        collector = Collector()
        system.clock += 1
        system.network = {"wifi": (15, 40)}
        collector.collect()
        system.clock += 1
        system.network = {"wifi": (16, 50)}

        _, details = collector.collect()

        assert details.network_sent_total == 6
        assert details.network_received_total == 30

    @pytest.mark.parametrize(
        ("function", "sample_fields", "detail_fields"),
        [
            ("cpu_percent", {"cpu_percent"}, {"core_percents"}),
            (
                "virtual_memory",
                {"memory_percent"},
                {"memory_used", "memory_total"},
            ),
            ("swap_memory", {"swap_percent"}, {"swap_used", "swap_total"}),
            ("disk_usage", {"disk_percent"}, {"disk_free", "disk_total"}),
            (
                "disk_io_counters",
                {"disk_read_rate", "disk_write_rate"},
                set[str](),
            ),
            (
                "net_io_counters",
                {"network_sent_rate", "network_received_rate"},
                {"network_sent_total", "network_received_total"},
            ),
            ("sensors_battery", {"battery_percent"}, {"power_plugged"}),
            ("boot_time", set[str](), {"uptime"}),
        ],
    )
    @pytest.mark.parametrize(
        "error", [psutil.AccessDenied(), OSError(), RuntimeError()]
    )
    def test_given_unreadable_metric_when_collecting_then_others_remain(
        self,
        system: FakeSystem,
        monkeypatch: pytest.MonkeyPatch,
        function: str,
        sample_fields: set[str],
        detail_fields: set[str],
        error: Exception,
    ) -> None:
        """Only the values from the failing function are missing."""
        monkeypatch.setattr(psutil, function, fail(error))
        collector = Collector()
        system.clock += 1

        sample, details = collector.collect()

        assert missing_fields(sample) == sample_fields
        assert missing_fields(details) == detail_fields

    def test_given_lasting_failure_when_collecting_then_logs_once(
        self,
        system: FakeSystem,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """The log does not repeat the failure for each sample."""
        collector = Collector()
        monkeypatch.setattr(psutil, "virtual_memory", fail(OSError("no")))

        collector.collect()
        collector.collect()

        assert caplog.messages == ["Cannot read memory: no"]

    def test_given_ended_failure_when_collecting_then_value_returns(
        self,
        system: FakeSystem,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """The value is back, and the log says so."""
        collector = Collector()
        with monkeypatch.context() as patch:
            patch.setattr(psutil, "virtual_memory", fail(OSError("no")))
            collector.collect()
        caplog.set_level(logging.INFO)

        sample, _ = collector.collect()

        assert sample.memory_percent == 60.0
        assert caplog.messages[-1] == "Reading memory works again"

    def test_given_no_battery_when_collecting_then_values_are_missing(
        self, system: FakeSystem
    ) -> None:
        """A computer without a battery is not shown as empty."""
        system.battery = None
        collector = Collector()

        sample, details = collector.collect()

        assert sample.battery_percent is None
        assert details.power_plugged is None

    def test_given_unknown_level_when_collecting_then_level_is_missing(
        self, system: FakeSystem
    ) -> None:
        """The value that Windows uses for unknown is not shown."""
        system.battery = SimpleNamespace(percent=255, power_plugged=False)
        collector = Collector()

        sample, details = collector.collect()

        assert sample.battery_percent is None
        assert details.power_plugged is False

    def test_given_no_disk_counters_when_collecting_then_has_no_rates(
        self, system: FakeSystem
    ) -> None:
        """Disk rates are missing when psutil finds no disk."""
        system.disk = None
        collector = Collector()
        system.clock += 1

        sample, _ = collector.collect()

        assert sample.disk_read_rate is None
        assert sample.disk_write_rate is None

    def test_given_future_boot_time_when_collecting_then_uptime_is_zero(
        self, system: FakeSystem
    ) -> None:
        """A changed clock never gives a negative uptime."""
        system.boot_time = NOW + 10.0
        collector = Collector()

        _, details = collector.collect()

        assert details.uptime == 0

    @pytest.mark.parametrize(
        ("platform", "expected"), [("win32", "D:\\"), ("linux", "/")]
    )
    def test_given_platform_when_collecting_then_reads_system_drive(
        self,
        system: FakeSystem,
        monkeypatch: pytest.MonkeyPatch,
        platform: str,
        expected: str,
    ) -> None:
        """Each system has its own way to name the system drive."""
        monkeypatch.setattr(
            collector_module, "sys", SimpleNamespace(platform=platform)
        )
        monkeypatch.setenv("SYSTEMDRIVE", "D:")
        collector = Collector()

        collector.collect()

        assert set(system.disk_usage_paths) == {expected}

    def test_given_real_system_when_collecting_then_values_are_plausible(
        self,
    ) -> None:
        """The real psutil gives values of the right type and range."""
        collector = Collector()

        sample, details = collector.collect()

        assert sample.cpu_percent is not None
        assert 0 <= sample.cpu_percent <= 100
        assert sample.memory_percent is not None
        assert 0 < sample.memory_percent <= 100
        assert sample.disk_percent is not None
        assert 0 < sample.disk_percent <= 100
        assert details.core_percents is not None
        assert len(details.core_percents) == psutil.cpu_count()
        assert details.memory_used is not None
        assert details.memory_total is not None
        assert 0 < details.memory_used < details.memory_total
        assert details.uptime is not None
        assert details.uptime > 0
