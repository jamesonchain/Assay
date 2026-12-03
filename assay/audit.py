from __future__ import annotations

import asyncio
import random

from .compare import aggregate, compare_pair
from .models import AggregateMetrics, CallRecord, Prompt, RequestSettings, VerdictResult
from .providers import OpenAICompatibleClient
from .verdict import decide


class AuditExecution:
    def __init__(
        self,
        result: VerdictResult,
        reference_records: list[CallRecord],
        provider_records: list[CallRecord],
    ) -> None:
        self.result = result
        self.reference_records = reference_records
        self.provider_records = provider_records


async def execute_audit(
    reference: OpenAICompatibleClient,
    provider: OpenAICompatibleClient,
    prompts: list[Prompt],
    settings: RequestSettings | None = None,
    baseline_runs: int = 3,
    seed: int = 0,
) -> AuditExecution:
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
    return AuditExecution(decide(observed, baselines), reference_records, provider_records)


async def run_audit(
    reference: OpenAICompatibleClient,
    provider: OpenAICompatibleClient,
    prompts: list[Prompt],
    settings: RequestSettings | None = None,
    baseline_runs: int = 3,
    seed: int = 0,
) -> VerdictResult:
    execution = await execute_audit(reference, provider, prompts, settings, baseline_runs, seed)
    return execution.result
