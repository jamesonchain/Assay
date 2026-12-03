from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: str
    content: str


class Prompt(BaseModel):
    id: str
    category: str
    text: str
    messages: list[ChatMessage] = Field(default_factory=list)
    source: str = "synthetic"

    def as_messages(self) -> list[dict[str, str]]:
        return [m.model_dump() for m in self.messages] or [{"role": "user", "content": self.text}]


class RequestSettings(BaseModel):
    temperature: float = 0.0
    top_p: float = 1.0
    max_tokens: int = 48
    seed: int | None = 0
    logprobs: bool = True


class ProviderConfig(BaseModel):
    name: str
    base_url: str
    model: str
    api_key_env: str | None = None
    timeout_seconds: float = 30.0
    concurrency: int = 4
    requests_per_second: float = 10.0


class CallRecord(BaseModel):
    prompt_id: str
    request: dict[str, Any]
    response: dict[str, Any] | None = None
    text: str = ""
    tokens: list[str] | None = None
    logprobs: list[float] | None = None
    finish_reason: str | None = None
    usage: dict[str, Any] | None = None
    latency_ms: float = 0.0
    error: str | None = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))


class PromptMetrics(BaseModel):
    exact_match: bool
    first_difference: int | None
    unit: str
    normalized_edit_similarity: float
    first_difference_logprob_gap: float | None = None


class AggregateMetrics(BaseModel):
    identical_percent: float
    average_before_first_difference: float | None
    first_difference_distribution: list[int]
    prompt_metrics: list[PromptMetrics]


class VerdictResult(BaseModel):
    verdict: str
    confidence: float
    confidence_interval: tuple[float, float]
    effect_size: float
    sample_size: int
    noise_level: float
    methodology_version: str = "1"
    evidence: AggregateMetrics
