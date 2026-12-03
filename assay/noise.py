from __future__ import annotations

import math
import random

from .models import AggregateMetrics


def bootstrap_difference(
    observed: list[float], baseline: list[float], seed: int = 0, rounds: int = 2000
) -> tuple[float, tuple[float, float], float]:
    if not observed or not baseline:
        return 0.0, (0.0, 1.0), 0.0
    effect = sum(observed) / len(observed) - sum(baseline) / len(baseline)
    rng = random.Random(seed)
    combined = observed + baseline
    samples = []
    for _ in range(rounds):
        a = [rng.choice(observed) for _ in observed]
        b = [rng.choice(baseline) for _ in baseline]
        samples.append(sum(a) / len(a) - sum(b) / len(b))
    samples.sort()
    low = samples[max(0, int(rounds * 0.025))]
    high = samples[min(rounds - 1, int(rounds * 0.975))]
    confidence = min(
        1.0, max(0.0, abs(effect) / (math.fsum(abs(x) for x in combined) / len(combined) + 1e-9))
    )
    return effect, (low, high), confidence


def noise_level(runs: list[AggregateMetrics]) -> float:
    values = [r.identical_percent for r in runs]
    if len(values) < 2:
        return 0.0
    mean = sum(values) / len(values)
    return (sum((value - mean) ** 2 for value in values) / len(values)) ** 0.5
