from __future__ import annotations

from .models import AggregateMetrics, VerdictResult
from .noise import bootstrap_difference


def decide(
    observed: AggregateMetrics, baseline: list[AggregateMetrics], min_sample: int = 8
) -> VerdictResult:
    base = baseline or [
        AggregateMetrics(
            identical_percent=100.0,
            average_before_first_difference=None,
            first_difference_distribution=[],
            prompt_metrics=[],
        )
    ]
    base_values = [item.identical_percent for item in base]
    observed_values = [observed.identical_percent]
    effect, interval, confidence = bootstrap_difference(observed_values, base_values)
    spread = max(base_values) - min(base_values) if base_values else 0.0
    if len(observed.prompt_metrics) < min_sample or spread > 20:
        verdict = "inconclusive"
    elif confidence >= 0.8 and effect < -10:
        verdict = "different"
    elif confidence >= 0.8 and abs(effect) <= 10:
        verdict = "consistent"
    else:
        verdict = "inconclusive"
    return VerdictResult(
        verdict=verdict,
        confidence=confidence,
        confidence_interval=interval,
        effect_size=effect,
        sample_size=len(observed.prompt_metrics),
        noise_level=spread,
        evidence=observed,
    )
