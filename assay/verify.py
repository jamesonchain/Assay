from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Sequence
from pathlib import Path
from statistics import mean, pstdev
from typing import Any

from .groundtruth import read_jsonl, validate_records
from .prompts import load_prompts


def score_teacher_forced(
    logits: Sequence[Sequence[float]],
    prompt_length: int,
    provider_token_ids: Sequence[int],
) -> dict[str, float | int]:
    """Score provider tokens against reference logits from one forward pass."""
    if not provider_token_ids:
        raise ValueError("provider output has no tokens")
    if prompt_length < 1:
        raise ValueError("prompt_length must be positive")
    required_rows = prompt_length - 1 + len(provider_token_ids)
    if len(logits) < required_rows:
        raise ValueError("reference logits do not cover all provider tokens")

    matches = 0
    logprob_total = 0.0
    for index, token_id in enumerate(provider_token_ids):
        row = logits[prompt_length - 1 + index]
        if not row or token_id < 0 or token_id >= len(row):
            raise ValueError("provider token is outside the reference vocabulary")
        maximum = max(row)
        normalizer = maximum + math.log(sum(math.exp(value - maximum) for value in row))
        logprob_total += row[token_id] - normalizer
        matches += int(token_id == max(range(len(row)), key=row.__getitem__))
    count = len(provider_token_ids)
    return {
        "agreement": matches / count,
        "average_logprob": logprob_total / count,
        "sample_size": count,
    }


def aggregate_scores(scores: list[dict[str, float | int]]) -> dict[str, float | int]:
    if not scores:
        raise ValueError("no teacher forced scores were available")
    agreements = [float(score["agreement"]) for score in scores]
    logprobs = [float(score["average_logprob"]) for score in scores]
    return {
        "agreement_mean": mean(agreements),
        "agreement_spread": pstdev(agreements),
        "logprob_mean": mean(logprobs),
        "logprob_spread": pstdev(logprobs),
        "sample_size": len(scores),
    }


def _prompt_inputs(tokenizer: object, prompt: object) -> object:
    messages = prompt.as_messages()  # type: ignore[attr-defined]
    if hasattr(tokenizer, "apply_chat_template"):
        return tokenizer.apply_chat_template(  # type: ignore[attr-defined]
            messages, tokenize=True, add_generation_prompt=True, return_tensors="pt"
        )
    return tokenizer(prompt.text, return_tensors="pt")["input_ids"]  # type: ignore[attr-defined,operator]


def verify_records(
    records: list[dict[str, Any]],
    model_name: str,
    tokenizer: object,
    reference_model: object,
    prompt_path: Path | None = None,
) -> tuple[dict[str, dict[str, float | int]], list[str]]:
    prompt_rows = load_prompts(prompt_path) if prompt_path else load_prompts()
    prompts = {prompt.id: prompt for prompt in prompt_rows}
    by_setup: dict[str, list[dict[str, float | int]]] = defaultdict(list)
    skipped: list[str] = []

    import torch

    for row in records:
        setup = str(row["setup_label"])
        if str(row["model"]) != model_name:
            skipped.append(
                f"setup {setup}, prompt {row['prompt_id']}: model is {row['model']}, "
                f"not the reference model {model_name}"
            )
            continue
        prompt_id = str(row["prompt_id"])
        prompt = prompts.get(prompt_id)
        if prompt is None:
            skipped.append(
                f"setup {setup}, prompt {prompt_id}: prompt ID is not in the prompt pool"
            )
            continue
        output_ids = tokenizer.encode(str(row["output_text"]), add_special_tokens=False)
        if not output_ids:
            skipped.append(f"setup {setup}, prompt {prompt_id}: provider output has no tokens")
            continue
        prompt_ids = _prompt_inputs(tokenizer, prompt)
        if prompt_ids.ndim == 1:
            prompt_ids = prompt_ids.unsqueeze(0)
        model_device = next(reference_model.parameters()).device
        prompt_ids = prompt_ids.to(model_device)
        prompt_length = int(prompt_ids.shape[1])
        output_tensor = torch.tensor([output_ids], dtype=prompt_ids.dtype, device=prompt_ids.device)
        input_ids = torch.cat([prompt_ids, output_tensor], dim=1)
        with torch.no_grad():
            logits = reference_model(input_ids=input_ids).logits[0].float().cpu().tolist()
        by_setup[setup].append(score_teacher_forced(logits, prompt_length, output_ids))

    return {setup: aggregate_scores(scores) for setup, scores in sorted(by_setup.items())}, skipped


def verify_files(
    paths: list[Path],
    model_name: str,
    prompt_path: Path | None = None,
) -> tuple[dict[str, dict[str, float | int]], list[str]]:
    records = [row for path in paths for row in read_jsonl(path)]
    errors = validate_records(records)
    if errors:
        raise ValueError("invalid ground truth data: " + "; ".join(errors))
    try:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
    except ImportError as exc:
        raise RuntimeError("install the GPU dependencies with pip install -e '.[gpu]'") from exc
    if not torch.cuda.is_available():
        raise RuntimeError("a CUDA GPU is required for teacher forced verification")
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    reference_model = AutoModelForCausalLM.from_pretrained(
        model_name, device_map="auto", dtype=torch.float16
    )
    return verify_records(records, model_name, tokenizer, reference_model, prompt_path)
