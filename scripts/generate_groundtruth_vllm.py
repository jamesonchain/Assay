"""Record JSONL rows from a local vLLM or Ollama OpenAI endpoint."""

from __future__ import annotations

import argparse
import asyncio
import json
from datetime import UTC, datetime
from pathlib import Path

from assay.models import Prompt, ProviderConfig, RequestSettings
from assay.providers import OpenAICompatibleClient


async def record(args: argparse.Namespace) -> None:
    texts = list(args.prompt or [])
    if args.prompt_file:
        texts.extend(
            line.strip()
            for line in args.prompt_file.read_text(encoding="utf-8").splitlines()
            if line.strip()
        )
    if not texts:
        raise SystemExit("provide at least one --prompt or --prompt-file")
    config = ProviderConfig(name="server", base_url=args.base_url, model=args.model)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    async with OpenAICompatibleClient(config) as client:
        with args.output.open("a", encoding="utf-8") as handle:
            for index, text in enumerate(texts[: args.limit], start=1):
                prompt = Prompt(
                    id=f"p{index:03d}", category="recorded", text=text, source="recorded"
                )
                record = await client.complete(prompt, RequestSettings())
                row = {
                    "model": args.model,
                    "setup_label": args.setup_label,
                    "engine_name": args.engine_name,
                    "gpu_type": args.gpu_type,
                    "batch_size": args.batch_size,
                    "prompt_id": prompt.id,
                    "output_text": record.text,
                    "tokens": record.tokens or [],
                    "logprobs": record.logprobs,
                    "timestamp": datetime.now(UTC).isoformat(),
                    "source_script": str(Path(__file__).name),
                }
                handle.write(json.dumps(row) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--prompt", action="append")
    parser.add_argument("--prompt-file", type=Path)
    parser.add_argument("--limit", type=int, default=12)
    parser.add_argument("--setup-label", default="server")
    parser.add_argument("--engine-name", default="vllm-or-ollama")
    parser.add_argument("--gpu-type", default="unknown")
    parser.add_argument("--batch-size", type=int, default=1)
    asyncio.run(record(parser.parse_args()))


if __name__ == "__main__":
    main()
