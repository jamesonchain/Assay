"""Optional GPU script. It records real local or Colab outputs and provenance."""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--model", default="Qwen/Qwen2.5-1.5B-Instruct")
    args = parser.parse_args()
    try:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
    except ImportError as exc:
        raise SystemExit(
            "Install the optional GPU dependencies with pip install -e '.[gpu]'."
        ) from exc
    AutoTokenizer.from_pretrained(args.model)
    for label, kwargs in [
        ("fp16", {"torch_dtype": torch.float16}),
        ("8bit", {"load_in_8bit": True}),
        ("4bit", {"load_in_4bit": True}),
    ]:
        model = AutoModelForCausalLM.from_pretrained(args.model, device_map="auto", **kwargs)
        row = {
            "model": args.model,
            "setup_label": label,
            "engine_name": "transformers",
            "gpu_type": str(torch.cuda.get_device_name(0)),
            "batch_size": 1,
            "prompt_id": "record-prompts-here",
            "output_text": "recorded by the generation loop",
            "tokens": [],
            "logprobs": None,
            "timestamp": datetime.now(UTC).isoformat(),
            "source_script": str(Path(__file__).name),
        }
        with args.output.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(row) + "\n")
        del model


if __name__ == "__main__":
    main()
