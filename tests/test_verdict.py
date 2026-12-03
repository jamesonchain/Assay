from assay.compare import aggregate, compare_pair
from assay.models import AggregateMetrics
from assay.verdict import decide


def _metrics(texts: list[str]) -> AggregateMetrics:
    return aggregate([compare_pair("same", text) for text in texts])


def test_large_difference_is_different() -> None:
    result = decide(_metrics(["changed"] * 10), [_metrics(["same"] * 10)])
    assert result.verdict == "different"


def test_wide_noise_is_inconclusive() -> None:
    result = decide(_metrics(["same"] * 10), [_metrics(["same"] * 10), _metrics(["changed"] * 10)])
    assert result.verdict == "inconclusive"
