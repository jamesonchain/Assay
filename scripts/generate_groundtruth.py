"""Optional GPU script. It records real local or Colab outputs and provenance."""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

from assay.prompts import load_prompts


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--model", default="Qwen/Qwen2.5-1.5B-Instruct")
    parser.add_argument("--limit", type=int, default=12)
    args = parser.parse_args()
    try:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
    except ImportError as exc:
        raise SystemExit(
            "Install the optional GPU dependencies with pip install -e '.[gpu]'."
        ) from exc
    tokenizer = AutoTokenizer.from_pretrained(args.model)
    prompts = load_prompts()[: args.limit]
    for label, kwargs in [
        ("fp16", {"torch_dtype": torch.float16}),
        ("8bit", {"load_in_8bit": True}),
        ("4bit", {"load_in_4bit": True}),
    ]:
        model = AutoModelForCausalLM.from_pretrained(args.model, device_map="auto", **kwargs)
        with args.output.open("a", encoding="utf-8") as handle:
            for prompt in prompts:
                encoded = tokenizer.apply_chat_template(
                    prompt.as_messages(), return_tensors="pt", add_generation_prompt=True
                ).to(model.device)
                generated = model.generate(encoded, do_sample=False, max_new_tokens=48)
                new_tokens = generated[0][encoded.shape[-1] :]
                row = {
                    "model": args.model,
                    "setup_label": label,
                    "engine_name": "transformers",
                    "gpu_type": str(torch.cuda.get_device_name(0)),
                    "batch_size": 1,
                    "prompt_id": prompt.id,
                    "output_text": tokenizer.decode(new_tokens, skip_special_tokens=True),
                    "tokens": tokenizer.convert_ids_to_tokens(new_tokens),
                    "logprobs": None,
                    "timestamp": datetime.now(UTC).isoformat(),
                    "source_script": str(Path(__file__).name),
                }
                handle.write(json.dumps(row) + "\n")
        del model


if __name__ == "__main__":
    main()
