"""Record JSONL rows from a local vLLM or Ollama OpenAI endpoint."""

from __future__ import annotations

import argparse
import asyncio
import json
from datetime import UTC, datetime
from pathlib import Path

from assay.models import Prompt, ProviderConfig, RequestSettings
from assay.providers import OpenAICompatibleClient


def _load_prompt_entries(path: Path) -> list[tuple[str, str]]:
    entries: list[tuple[str, str]] = []
    for index, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        value = line.strip()
        if not value:
            continue
        try:
            payload = json.loads(value)
        except json.JSONDecodeError:
            payload = None
        if isinstance(payload, dict) and "id" in payload and "text" in payload:
            entries.append((str(payload["id"]), str(payload["text"])))
        elif "\t" in value:
            prompt_id, text = value.split("\t", 1)
            entries.append((prompt_id, text))
        else:
            entries.append((f"p{index:03d}", value))
    return entries


async def record(args: argparse.Namespace) -> None:
    entries = [(f"p{index:03d}", text) for index, text in enumerate(args.prompt or [], start=1)]
    if args.prompt_file:
        entries.extend(_load_prompt_entries(args.prompt_file))
    if not entries:
        raise SystemExit("provide at least one --prompt or --prompt-file")
    config = ProviderConfig(name="server", base_url=args.base_url, model=args.model)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    async with OpenAICompatibleClient(config) as client:
        with args.output.open("a", encoding="utf-8") as handle:
            for prompt_id, text in entries[: args.limit]:
                prompt = Prompt(id=prompt_id, category="recorded", text=text, source="recorded")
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
                    "quantization_verified": "none",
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
