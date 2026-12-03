import httpx
import pytest

from assay.mock_server import create_mock_app


@pytest.mark.asyncio
async def test_mock_modes_are_local_and_synthetic() -> None:
    transport = httpx.ASGITransport(app=create_mock_app("different"))
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/chat/completions", json={"messages": [{"role": "user", "content": "hi"}]}
        )
    assert "alternate" in response.json()["choices"][0]["message"]["content"]
