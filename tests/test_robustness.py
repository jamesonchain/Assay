import asyncio
import time
from pathlib import Path

import httpx
import pytest
from typer.testing import CliRunner

from assay.cli import app
from assay.models import Prompt, ProviderConfig, RequestSettings
from assay.providers import OpenAICompatibleClient, RateLimiter


@pytest.mark.asyncio
async def test_retry_then_success() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            return httpx.Response(503, json={"error": "temporary"})
        return httpx.Response(200, json={"choices": [{"message": {"content": "ok"}}]})

    async with OpenAICompatibleClient(
        ProviderConfig(name="x", base_url="http://test", model="m", requests_per_second=1000),
        httpx.AsyncClient(transport=httpx.MockTransport(handler)),
    ) as client:
        record = await client.complete(
            Prompt(id="p", category="test", text="hi"), RequestSettings()
        )
    assert calls == 2
    assert record.text == "ok"


@pytest.mark.asyncio
async def test_timeout_is_recorded_after_retries() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        raise httpx.ReadTimeout("slow", request=request)

    async with OpenAICompatibleClient(
        ProviderConfig(name="x", base_url="http://test", model="m", requests_per_second=1000),
        httpx.AsyncClient(transport=httpx.MockTransport(handler)),
    ) as client:
        record = await client.complete(
            Prompt(id="p", category="test", text="hi"), RequestSettings(), retries=1
        )
    assert calls == 2
    assert "slow" in (record.error or "")


@pytest.mark.asyncio
async def test_logprob_fallback_is_clean() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"choices": [{"message": {"content": "text"}}]})

    async with OpenAICompatibleClient(
        ProviderConfig(name="x", base_url="http://test", model="m"),
        httpx.AsyncClient(transport=httpx.MockTransport(handler)),
    ) as client:
        record = await client.complete(
            Prompt(id="p", category="test", text="hi"), RequestSettings()
        )
    assert record.text == "text"
    assert record.logprobs is None


@pytest.mark.asyncio
async def test_rate_limiter_enforces_spacing() -> None:
    limiter = RateLimiter(20)
    started = time.perf_counter()
    await asyncio.gather(limiter.wait(), limiter.wait())
    assert time.perf_counter() - started >= 0.04


def test_scheduled_command_writes_scoreboard(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config = tmp_path / "providers.yaml"
    config.write_text(
        "reference:\n  base_url: http://reference\n  model: ref\n"
        "provider:\n  base_url: http://provider\n  model: model\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(
        "assay.cli._run_one",
        lambda *args: {"provider": "provider", "verdict": "consistent", "confidence": 0.9},
    )
    result = CliRunner().invoke(
        app,
        [
            "run-scheduled",
            "--config",
            str(config),
            "--scoreboard",
            str(tmp_path / "scoreboard.json"),
        ],
    )
    assert result.exit_code == 0, result.stdout
    assert '"provider": "provider"' in (tmp_path / "scoreboard.json").read_text(encoding="utf-8")
