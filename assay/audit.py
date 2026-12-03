from __future__ import annotations

import asyncio
import random

from .compare import aggregate, compare_pair
from .models import AggregateMetrics, Prompt, RequestSettings, VerdictResult
from .providers import OpenAICompatibleClient
from .verdict import decide


async def run_audit(
    reference: OpenAICompatibleClient,
    provider: OpenAICompatibleClient,
    prompts: list[Prompt],
    settings: RequestSettings | None = None,
    baseline_runs: int = 3,
    seed: int = 0,
) -> VerdictResult:
    request_settings = settings or RequestSettings()
    ordered = random.Random(seed).sample(prompts, len(prompts))
    reference_records = await asyncio.gather(
        *(reference.complete(prompt, request_settings) for prompt in ordered)
    )
    provider_records = await asyncio.gather(
        *(provider.complete(prompt, request_settings) for prompt in ordered)
    )
    observed = aggregate(
        [
            compare_pair(
                left.text,
                right.text,
                left.tokens,
                right.tokens,
                left.logprobs,
                right.logprobs,
            )
            for left, right in zip(reference_records, provider_records, strict=True)
        ]
    )
    baselines: list[AggregateMetrics] = []
    for _ in range(max(0, baseline_runs)):
        repeat = await asyncio.gather(
            *(reference.complete(prompt, request_settings) for prompt in ordered)
        )
        baselines.append(
            aggregate(
                [
                    compare_pair(left.text, right.text, left.tokens, right.tokens)
                    for left, right in zip(reference_records, repeat, strict=True)
                ]
            )
        )
    return decide(observed, baselines)
