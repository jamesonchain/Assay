from __future__ import annotations

import asyncio
import os
import time
from typing import Any

import httpx

from .models import CallRecord, Prompt, ProviderConfig, RequestSettings


class RateLimiter:
    def __init__(self, rate: float) -> None:
        self.delay = 1.0 / max(rate, 0.01)
        self._lock = asyncio.Lock()
        self._last = 0.0

    async def wait(self) -> None:
        async with self._lock:
            now = time.monotonic()
            pause = self.delay - (now - self._last)
            if pause > 0:
                await asyncio.sleep(pause)
            self._last = time.monotonic()


class OpenAICompatibleClient:
    def __init__(self, config: ProviderConfig, client: httpx.AsyncClient | None = None) -> None:
        self.config = config
        self._client = client
        self._owned = client is None
        self._semaphore = asyncio.Semaphore(config.concurrency)
        self._limiter = RateLimiter(config.requests_per_second)

    async def __aenter__(self) -> OpenAICompatibleClient:
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=httpx.Timeout(self.config.timeout_seconds))
        return self

    async def __aexit__(self, *_: object) -> None:
        if self._owned and self._client is not None:
            await self._client.aclose()

    async def complete(
        self, prompt: Prompt, settings: RequestSettings, retries: int = 2
    ) -> CallRecord:
        request: dict[str, Any] = {
            "model": self.config.model,
            "messages": prompt.as_messages(),
            **settings.model_dump(),
        }
        headers = {}
        if self.config.api_key_env:
            key = os.getenv(self.config.api_key_env)
            if key:
                headers["Authorization"] = f"Bearer {key}"
        async with self._semaphore:
            for attempt in range(retries + 1):
                await self._limiter.wait()
                started = time.perf_counter()
                try:
                    assert self._client is not None, "use client as an async context manager"
                    response = await self._client.post(
                        f"{self.config.base_url.rstrip('/')}/chat/completions",
                        json=request,
                        headers=headers,
                    )
                    response.raise_for_status()
                    raw = response.json()
                    choice = raw.get("choices", [{}])[0]
                    message = choice.get("message", {})
                    text = str(message.get("content", ""))
                    token_data = (
                        choice.get("logprobs", {}).get("content")
                        if isinstance(choice.get("logprobs"), dict)
                        else None
                    )
                    tokens = (
                        [str(item.get("token", "")) for item in token_data] if token_data else None
                    )
                    logprobs = (
                        [float(item["logprob"]) for item in token_data if "logprob" in item]
                        if token_data
                        else None
                    )
                    return CallRecord(
                        prompt_id=prompt.id,
                        request=request,
                        response=raw,
                        text=text,
                        tokens=tokens,
                        logprobs=logprobs,
                        finish_reason=choice.get("finish_reason"),
                        usage=raw.get("usage"),
                        latency_ms=(time.perf_counter() - started) * 1000,
                    )
                except (httpx.HTTPError, ValueError, AssertionError) as exc:
                    if attempt >= retries:
                        return CallRecord(
                            prompt_id=prompt.id,
                            request=request,
                            error=str(exc),
                            latency_ms=(time.perf_counter() - started) * 1000,
                        )
                    await asyncio.sleep(0.1 * (2**attempt))
        raise RuntimeError("unreachable")
