"""Optional server path. The server must be a local vLLM or Ollama OpenAI endpoint."""

from __future__ import annotations

import argparse
import asyncio

from assay.models import Prompt, ProviderConfig, RequestSettings
from assay.providers import OpenAICompatibleClient


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--prompt", action="append", required=True)
    args = parser.parse_args()
    config = ProviderConfig(name="server", base_url=args.base_url, model=args.model)
    async with OpenAICompatibleClient(config) as client:
        for index, text in enumerate(args.prompt):
            record = await client.complete(
                Prompt(id=f"p{index}", category="recorded", text=text), RequestSettings()
            )
            print(record.model_dump_json())


if __name__ == "__main__":
    asyncio.run(main())
