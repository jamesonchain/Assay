import httpx
import pytest

from assay.models import Prompt, ProviderConfig, RequestSettings
from assay.providers import OpenAICompatibleClient


@pytest.mark.asyncio
async def test_provider_parses_text_and_logprobs() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {"content": "ok"},
                        "finish_reason": "stop",
                        "logprobs": {"content": [{"token": "ok", "logprob": -0.1}]},
                    }
                ],
                "usage": {"total_tokens": 1},
            },
        )

    async with OpenAICompatibleClient(
        ProviderConfig(name="x", base_url="http://test", model="test-model"),
        httpx.AsyncClient(transport=httpx.MockTransport(handler)),
    ) as client:
        record = await client.complete(
            Prompt(id="p", category="test", text="hi"), RequestSettings()
        )
    assert record.text == "ok"
    assert record.logprobs == [-0.1]
