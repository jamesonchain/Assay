from __future__ import annotations

import hashlib

from fastapi import FastAPI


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
