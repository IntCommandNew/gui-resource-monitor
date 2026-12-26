"""Tests for the recent samples kept in memory."""

from resource_monitor.history import History, Statistics, summarize
from resource_monitor.sample import Sample


def make_sample(timestamp: int) -> Sample:
    """Return a sample that has only a timestamp."""
    return Sample(timestamp, *[None] * 9)


def make_history(max_samples: int, count: int) -> History:
    """Return a history after adding samples 0 to count - 1."""
    history = History(max_samples)
    for timestamp in range(count):
        history.add(make_sample(timestamp))
    return history


class TestHistory:
    """Tests for `History`."""

    def test_given_new_history_when_reading_then_it_is_empty(self) -> None:
        """A new history holds no samples."""
        history = History()

        samples = history.samples()

        assert samples == ()
        assert len(history) == 0

    def test_given_two_samples_when_reading_then_oldest_is_first(
        self,
    ) -> None:
        """Samples come back in the order in which they were added."""
        history = make_history(max_samples=10, count=2)

        samples = history.samples()

        assert samples == (make_sample(0), make_sample(1))

    def test_given_full_history_when_adding_then_oldest_is_dropped(
        self,
    ) -> None:
        """The size limit holds, and the newest samples stay."""
        history = make_history(max_samples=3, count=1000)

        history.add(make_sample(1000))

        assert history.samples() == (
            make_sample(998),
            make_sample(999),
            make_sample(1000),
        )

    def test_given_earlier_copy_when_adding_then_copy_is_unchanged(
        self,
    ) -> None:
        """Adding a sample does not affect an earlier copy."""
        history = make_history(max_samples=10, count=1)
        copy = history.samples()

        history.add(make_sample(1))

        assert copy == (make_sample(0),)


class TestSummarize:
    """Tests for `summarize`."""

    def test_given_missing_values_when_summarizing_then_ignores_them(
        self,
    ) -> None:
        """Missing values do not count as zero."""
        assert summarize([10.0, None, 30.0]) == Statistics(20.0, 30.0)

    def test_given_zeros_when_summarizing_then_counts_them(self) -> None:
        """Zero is a value, unlike a missing one."""
        assert summarize([0.0, 30.0]) == Statistics(15.0, 30.0)

    def test_given_no_known_values_when_summarizing_then_has_none(
        self,
    ) -> None:
        """Without values, there is no average and no highest."""
        assert summarize([None, None]) == Statistics(None, None)
