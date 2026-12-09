from __future__ import annotations

import time
from collections import defaultdict
from pathlib import Path
from typing import Any, TextIO

from .groundtruth import evaluate, read_jsonl


def _first_difference(left: list[Any], right: list[Any]) -> int | None:
    for index, (left_item, right_item) in enumerate(zip(left, right, strict=False)):
        if left_item != right_item:
            return index
    if len(left) != len(right):
        return min(len(left), len(right))
    return None


def _pause(enabled: bool) -> None:
    if enabled:
        time.sleep(1.0)


def run_demo(path: Path, output: TextIO, pause: bool = False) -> None:
    records = read_jsonl(path)
    by_label: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in records:
        by_label[str(row["setup_label"])].append(row)

    reference_label = "reference" if "reference" in by_label else "fp16"
    reference_rows = {str(row["prompt_id"]): row for row in by_label[reference_label]}
    swap_rows = {str(row["prompt_id"]): row for row in by_label.get("4bit", [])}
    prompt_id = next(
        prompt
        for prompt, row in swap_rows.items()
        if prompt in reference_rows
        and _first_difference(reference_rows[prompt]["tokens"], row["tokens"]) is not None
    )
    reference_row = reference_rows[prompt_id]
    swap_row = swap_rows[prompt_id]
    first = _first_difference(reference_row["tokens"], swap_row["tokens"])

    print("=== 1. Prompt comparison ===", file=output)
    print(f"Prompt ID: {prompt_id}", file=output)
    print("FP16 output:", file=output)
    print(reference_row["output_text"], file=output)
    print("4bit output:", file=output)
    print(swap_row["output_text"], file=output)
    if first is None:
        print("First differing token: none", file=output)
    else:
        print(f"First differing token: {first + 1}", file=output)
        print(f"FP16 token: {reference_row['tokens'][first]}", file=output)
        print(f"4bit token: {swap_row['tokens'][first]}", file=output)
    _pause(pause)

    control_labels = [
        label for label in ("fp16-repeat-1", "fp16-repeat-batch-8") if label in by_label
    ]
    if not control_labels:
        control_labels = [
            label
            for label in ("control_same_hardware", "control_different_engine")
            if label in by_label
        ]
    print("=== 2. Noise controls ===", file=output)
    for label in control_labels:
        rows = {str(row["prompt_id"]): row for row in by_label[label]}
        differing = sum(
            prompt in reference_rows and reference_rows[prompt]["output_text"] != row["output_text"]
            for prompt, row in rows.items()
        )
        print(f"{label}: {differing}/{len(rows)} prompts differed", file=output)
    _pause(pause)

    results = evaluate(records, "same-hardware", control_labels or None)
    print("=== 3. Evaluation ===", file=output)
    print("Swap type | Detection rate | False positive rate | Prompts needed", file=output)
    for label, values in results.items():
        if values["row_type"] == "swap":
            print(
                f"{label} | {values['detection_rate']} | "
                f"{values['false_positive_rate']} | {values['prompts_needed']}",
                file=output,
            )
    _pause(pause)

    sample = next(iter(reference_rows.values()))
    print("=== 4. Dataset note ===", file=output)
    label = "real-colab" if path.name == "qwen-colab.jsonl" else "synthetic"
    print(f"Dataset label: {label}", file=output)
    print(f"Model: {sample['model']}", file=output)
    print(f"GPU: {sample['gpu_type']}", file=output)
    print(f"Engine: {sample['engine_name']}", file=output)
    print(f"Prompts: {len(reference_rows)}", file=output)
    print("One model, one GPU, one swap type. See LIMITS.md.", file=output)
