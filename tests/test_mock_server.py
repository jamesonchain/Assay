import httpx
import pytest

from assay.mock_server import MOCK_PROVIDER_REPLY, create_mock_app, create_mock_provider_app


@pytest.mark.asyncio
async def test_mock_modes_are_local_and_synthetic() -> None:
    transport = httpx.ASGITransport(app=create_mock_app("different"))
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/chat/completions", json={"messages": [{"role": "user", "content": "hi"}]}
        )
    assert "alternate" in response.json()["choices"][0]["message"]["content"]


@pytest.mark.asyncio
async def test_openai_mock_provider_models_completion_and_streaming() -> None:
    transport = httpx.ASGITransport(app=create_mock_provider_app())
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        models = await client.get("/v1/models")
        completion = await client.post(
            "/v1/chat/completions",
            json={"model": "synthetic-mock", "messages": [{"role": "user", "content": "hi"}]},
        )
        streamed = await client.post(
            "/v1/chat/completions",
            json={
                "model": "synthetic-mock",
                "messages": [{"role": "user", "content": "hi"}],
                "stream": True,
            },
        )

    assert models.json()["data"][0]["id"] == "synthetic-mock"
    assert completion.json()["choices"][0]["message"]["content"] == MOCK_PROVIDER_REPLY
    assert streamed.headers["content-type"].startswith("text/event-stream")
    assert MOCK_PROVIDER_REPLY in streamed.text
    assert "data: [DONE]" in streamed.text
