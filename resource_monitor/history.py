"""Recent samples, kept in memory, and statistics about them."""

from collections import deque
from collections.abc import Iterable
from typing import NamedTuple

from resource_monitor.sample import Sample

DEFAULT_MAX_SAMPLES = 300


class History:
    """The most recent samples, up to a fixed number.

    When the history is full, each new sample replaces the oldest one.
    Use a history from one thread only.
    """

    def __init__(self, max_samples: int = DEFAULT_MAX_SAMPLES) -> None:
        """Create an empty history.

        The default holds five minutes at one sample per second.
        """
        self._samples: deque[Sample] = deque(maxlen=max_samples)

    def __len__(self) -> int:
        """Return the number of samples held now."""
        return len(self._samples)

    def add(self, sample: Sample) -> None:
        """Add the newest sample."""
        self._samples.append(sample)

    def samples(self) -> tuple[Sample, ...]:
        """Return a copy of the samples, from oldest to newest."""
        return tuple(self._samples)


class Statistics(NamedTuple):
    """The average and highest of some values, or None without any."""

    average: float | None
    highest: float | None


def summarize(values: Iterable[float | None]) -> Statistics:
    """Return statistics about the values, leaving out missing ones."""
    known = [value for value in values if value is not None]
    if not known:
        return Statistics(None, None)
    return Statistics(sum(known) / len(known), max(known))
