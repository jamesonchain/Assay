from __future__ import annotations

import difflib
from collections.abc import Sequence

from .models import AggregateMetrics, PromptMetrics


def _edit_similarity(left: str, right: str) -> float:
    return difflib.SequenceMatcher(a=left, b=right).ratio()


def compare_pair(
    reference: str,
    candidate: str,
    reference_tokens: Sequence[str] | None = None,
    candidate_tokens: Sequence[str] | None = None,
    reference_logprobs: Sequence[float] | None = None,
    candidate_logprobs: Sequence[float] | None = None,
) -> PromptMetrics:
    left = list(reference_tokens) if reference_tokens is not None else list(reference)
    right = list(candidate_tokens) if candidate_tokens is not None else list(candidate)
    first = next(
        (i for i, pair in enumerate(zip(left, right, strict=False)) if pair[0] != pair[1]),
        None,
    )
    if first is None and len(left) != len(right):
        first = min(len(left), len(right))
    gap = None
    if first is not None and reference_logprobs and candidate_logprobs:
        if first < len(reference_logprobs) and first < len(candidate_logprobs):
            gap = abs(reference_logprobs[first] - candidate_logprobs[first])
    return PromptMetrics(
        exact_match=reference == candidate,
        first_difference=first,
        unit="tokens" if reference_tokens is not None else "characters",
        normalized_edit_similarity=_edit_similarity(reference, candidate),
        first_difference_logprob_gap=gap,
    )


def aggregate(metrics: list[PromptMetrics]) -> AggregateMetrics:
    differences = [m.first_difference for m in metrics if m.first_difference is not None]
    before = [m.first_difference for m in metrics if m.first_difference is not None]
    return AggregateMetrics(
        identical_percent=(sum(m.exact_match for m in metrics) / len(metrics) * 100)
        if metrics
        else 0.0,
        average_before_first_difference=(sum(before) / len(before)) if before else None,
        first_difference_distribution=differences,
        prompt_metrics=metrics,
    )
