"""Optional GPU script for recording real local or Colab outputs."""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

from assay.prompts import sample_prompts


def _quantization_from_label(setup_label: str) -> str:
    label = setup_label.lower()
    if "4bit" in label:
        return "4bit"
    if "8bit" in label:
        return "8bit"
    return "none"


def _load_kwargs(
    torch: object,
    setup_label: str,
    bitsandbytes_config_cls: object | None = None,
    quantization: str | None = None,
) -> dict[str, object]:
    selected = quantization or _quantization_from_label(setup_label)
    if selected == "4bit":
        if bitsandbytes_config_cls is None:
            from transformers import BitsAndBytesConfig

            bitsandbytes_config_cls = BitsAndBytesConfig
        return {
            "quantization_config": bitsandbytes_config_cls(  # type: ignore[operator]
                load_in_4bit=True,
                bnb_4bit_compute_dtype=torch.float16,  # type: ignore[attr-defined]
                bnb_4bit_quant_type="nf4",
            )
        }
    if selected == "8bit":
        if bitsandbytes_config_cls is None:
            from transformers import BitsAndBytesConfig

            bitsandbytes_config_cls = BitsAndBytesConfig
        return {
            "quantization_config": bitsandbytes_config_cls(  # type: ignore[operator]
                load_in_8bit=True,
            )
        }
    if selected != "none":
        raise ValueError("quantization must be none, 4bit, or 8bit")
    return {"dtype": torch.float16}  # type: ignore[attr-defined]


def _verified_quantization(model: object, requested: str) -> str:
    if requested == "none":
        return "none"
    modules = getattr(model, "modules", lambda: [])()
    names = [f"{type(module).__module__}.{type(module).__name__}".lower() for module in modules]
    marker = "4bit" if requested == "4bit" else "8bit"
    if any("bitsandbytes" in name and marker in name for name in names):
        return requested
    raise RuntimeError(
        f"requested {requested} quantization for {getattr(model, 'name_or_path', 'model')}, "
        "but no matching bitsandbytes quantized linear layer was found"
    )


def _load_model(
    args: argparse.Namespace,
    torch: object,
    model_class: object,
    requested_quantization: str,
) -> tuple[object, str]:
    model = model_class.from_pretrained(  # type: ignore[attr-defined]
        args.model,
        device_map="auto",
        **_load_kwargs(torch, args.setup_label, quantization=requested_quantization),
    )
    return model, _verified_quantization(model, requested_quantization)


def _record_setup(
    *,
    args: argparse.Namespace,
    torch: object,
    model: object,
    tokenizer: object,
    prompts: list[object],
    handle: object,
    verified_quantization: str,
) -> str:
    tokenizer.padding_side = "left"  # type: ignore[attr-defined]
    if tokenizer.pad_token_id is None:  # type: ignore[attr-defined]
        tokenizer.pad_token = tokenizer.eos_token  # type: ignore[attr-defined]
    for start in range(0, len(prompts), args.batch_size):
        batch = prompts[start : start + args.batch_size]
        rendered = [
            tokenizer.apply_chat_template(  # type: ignore[attr-defined]
                prompt.as_messages(), tokenize=False, add_generation_prompt=True
            )
            for prompt in batch
        ]
        encoded = tokenizer(rendered, return_tensors="pt", padding=True).to(model.device)  # type: ignore[attr-defined]
        generated = model.generate(  # type: ignore[attr-defined]
            **encoded, do_sample=False, max_new_tokens=args.max_new_tokens
        )
        input_width = encoded["input_ids"].shape[1]
        for prompt, output_ids in zip(batch, generated[:, input_width:], strict=True):
            row = {
                "model": args.model,
                "setup_label": args.setup_label,
                "engine_name": "transformers",
                "gpu_type": str(torch.cuda.get_device_name(0)),  # type: ignore[attr-defined]
                "batch_size": args.batch_size,
                "prompt_id": prompt.id,
                "output_text": tokenizer.decode(output_ids, skip_special_tokens=True),  # type: ignore[attr-defined]
                "tokens": tokenizer.convert_ids_to_tokens(output_ids.tolist()),  # type: ignore[attr-defined]
                "logprobs": None,
                "timestamp": datetime.now(UTC).isoformat(),
                "source_script": str(Path(__file__).name),
                "quantization_verified": verified_quantization,
            }
            handle.write(json.dumps(row) + "\n")
    del model
    torch.cuda.empty_cache()  # type: ignore[attr-defined]
    return verified_quantization


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--model", default="Qwen/Qwen2.5-1.5B-Instruct")
    parser.add_argument("--limit", type=int, default=12)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--max-new-tokens", type=int, default=48)
    parser.add_argument("--batch-size", type=int, default=1)
    parser.add_argument("--quantization", choices=["none", "4bit", "8bit"])
    parser.add_argument(
        "--setup-label",
        help="Run one setup. Labels beginning with fp16, 4bit, or 8bit select the loader.",
    )
    parser.add_argument("--append", action="store_true", help="Append to an existing JSONL file.")
    args = parser.parse_args()
    if args.limit < 1 or args.batch_size < 1 or args.max_new_tokens < 1:
        raise SystemExit("limit, batch-size, and max-new-tokens must be positive")
    try:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
    except ImportError as exc:
        raise SystemExit(
            "Install the optional GPU dependencies with pip install -e '.[gpu]'."
        ) from exc
    if not torch.cuda.is_available():
        raise SystemExit("A CUDA GPU is required. Select a free Colab T4 runtime.")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    prompts = sample_prompts(args.limit, args.seed)
    setups = [args.setup_label] if args.setup_label else ["fp16", "8bit", "4bit"]
    tokenizer = AutoTokenizer.from_pretrained(args.model)
    for index, setup_label in enumerate(setups):
        args.setup_label = setup_label
        requested_quantization = args.quantization or _quantization_from_label(setup_label)
        mode = "a" if args.append or index else "w"
        model, verified_quantization = _load_model(
            args, torch, AutoModelForCausalLM, requested_quantization
        )
        with args.output.open(mode, encoding="utf-8") as handle:
            _record_setup(
                args=args,
                torch=torch,
                model=model,
                tokenizer=tokenizer,
                prompts=prompts,
                handle=handle,
                verified_quantization=verified_quantization,
            )


if __name__ == "__main__":
    main()
