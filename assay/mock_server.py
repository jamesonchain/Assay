from __future__ import annotations

import hashlib
import json
from collections.abc import AsyncIterator

from fastapi import FastAPI
from fastapi.responses import StreamingResponse

MOCK_PROVIDER_REPLY = "This is a synthetic mock provider."


def create_mock_app(mode: str = "exact") -> FastAPI:
    """Create a local OpenAI compatible app for tests and demos.

    Modes are exact, noisy, and different. All outputs are synthetic.
    """
    app = FastAPI()

    @app.post("/chat/completions")
    async def completions(payload: dict[str, object]) -> dict[str, object]:
        messages = payload.get("messages", [])
        prompt = str(messages[-1].get("content", "")) if messages else ""
        digest = hashlib.sha256(prompt.encode()).hexdigest()[:8]
        text = f"synthetic answer {digest}"
        if mode == "different":
            text = f"synthetic alternate {digest}"
        elif mode == "noisy" and int(digest[0], 16) % 3 == 0:
            text += " with normal noise"
        response: dict[str, object] = {
            "id": "mock",
            "choices": [
                {"message": {"role": "assistant", "content": text}, "finish_reason": "stop"}
            ],
            "usage": {"prompt_tokens": len(prompt.split()), "completion_tokens": len(text.split())},
        }
        if payload.get("logprobs"):
            response["choices"][0]["logprobs"] = {"content": []}  # type: ignore[index]
        return response

    return app


def create_mock_provider_app() -> FastAPI:
    """Create an OpenAI-compatible provider that always returns a synthetic reply."""
    app = FastAPI()

    @app.get("/v1/models")
    async def models() -> dict[str, object]:
        return {
            "object": "list",
            "data": [{"id": "synthetic-mock", "object": "model", "owned_by": "assay"}],
        }

    @app.post("/v1/chat/completions", response_model=None)
    async def completions(payload: dict[str, object]) -> dict[str, object] | StreamingResponse:
        if payload.get("stream") is True:

            async def stream() -> AsyncIterator[str]:
                chunk = {
                    "id": "demo-mock-provider",
                    "object": "chat.completion.chunk",
                    "created": 0,
                    "model": "synthetic-mock",
                    "choices": [
                        {
                            "index": 0,
                            "delta": {"content": MOCK_PROVIDER_REPLY},
                            "finish_reason": None,
                        }
                    ],
                }
                yield f"data: {json.dumps(chunk)}\n\n"
                finish = {
                    "id": "demo-mock-provider",
                    "object": "chat.completion.chunk",
                    "created": 0,
                    "model": "synthetic-mock",
                    "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
                }
                yield f"data: {json.dumps(finish)}\n\n"
                yield "data: [DONE]\n\n"

            return StreamingResponse(stream(), media_type="text/event-stream")

        return {
            "id": "demo-mock-provider",
            "object": "chat.completion",
            "created": 0,
            "model": "synthetic-mock",
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": MOCK_PROVIDER_REPLY},
                    "finish_reason": "stop",
                }
            ],
            "usage": {"prompt_tokens": 0, "completion_tokens": 7, "total_tokens": 7},
        }

    return app
