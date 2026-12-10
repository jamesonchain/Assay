from __future__ import annotations

import time
from collections import defaultdict
from pathlib import Path
from typing import Any, TextIO

from .groundtruth import evaluate_files, load_exclusions, read_jsonl
from .prompts import load_prompts

DEFAULT_DATA_FILES = [
    Path("data/groundtruth/qwen-colab.jsonl"),
    Path("data/groundtruth/qwen-extra-colab-v2.jsonl"),
    Path("data/groundtruth/tinyllama-4bit-colab-v3.jsonl"),
]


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


def _rows_by_label(rows: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[str(row["setup_label"])].append(row)
    return grouped


def _reference_label(labels: set[str]) -> str | None:
    if "reference" in labels:
        return "reference"
    if "fp16" in labels:
        return "fp16"
    return next((label for label in sorted(labels) if label.endswith("-fp16")), None)


def _choose_example(rows: list[dict[str, Any]]) -> tuple[str, dict[str, Any], dict[str, Any], int]:
    by_label = _rows_by_label(rows)
    reference_label = _reference_label(set(by_label))
    if reference_label is None or "4bit" not in by_label:
        raise ValueError("the input has no fp16 and 4bit rows for an example")
    reference = {str(row["prompt_id"]): row for row in by_label[reference_label]}
    swaps = {str(row["prompt_id"]): row for row in by_label["4bit"]}
    candidates: list[tuple[int, str, dict[str, Any], dict[str, Any], int]] = []
    fallback: list[tuple[int, str, dict[str, Any], dict[str, Any], int]] = []
    for prompt_id in sorted(set(reference) & set(swaps)):
        reference_row = reference[prompt_id]
        swap_row = swaps[prompt_id]
        if not reference_row["output_text"] or not swap_row["output_text"]:
            continue
        first = _first_difference(reference_row["tokens"], swap_row["tokens"])
        if first is not None:
            item = (int(prompt_id.removeprefix("p")), prompt_id, reference_row, swap_row, first)
            fallback.append(item)
            if first >= 5:
                candidates.append(item)
    if not candidates:
        if not fallback:
            raise ValueError("no Qwen 4bit output differs from its fp16 reference")
        candidates = fallback
    _number, prompt_id, reference_row, swap_row, first = min(candidates)
    return prompt_id, reference_row, swap_row, first


def _prompt_text(prompt_id: str) -> str:
    prompts = {prompt.id: prompt.text for prompt in load_prompts()}
    try:
        return prompts[prompt_id]
    except KeyError as exc:
        raise ValueError(f"prompt {prompt_id} is missing from the Assay prompt pool") from exc


def _control_rows(
    model_rows: list[dict[str, Any]],
) -> tuple[dict[str, list[dict[str, Any]]], dict[str, dict[str, Any]]]:
    by_label = _rows_by_label(model_rows)
    reference_label = _reference_label(set(by_label))
    if reference_label is None:
        return {}, {}
    reference = {str(row["prompt_id"]): row for row in by_label[reference_label]}
    controls = {
        label: rows
        for label, rows in by_label.items()
        if "repeat" in label.lower() or "cross-engine" in label.lower()
    }
    return controls, reference


def _control_name(label: str) -> str:
    lowered = label.lower()
    if "cross-engine" in lowered:
        return "vLLM cross engine"
    if "repeat-batch" in lowered:
        return "batch size 8"
    return "fp16 repeat"


def _print_control(
    output: TextIO,
    model: str,
    label: str,
    rows: list[dict[str, Any]] | None,
    reference: dict[str, dict[str, Any]],
) -> None:
    if not rows:
        print(f"{model}, {_control_name(label)}: not recorded", file=output)
        return
    differing = sum(
        prompt_id in reference and reference[prompt_id]["output_text"] != row["output_text"]
        for row in rows
        for prompt_id in [str(row["prompt_id"])]
    )
    matched = sum(str(row["prompt_id"]) in reference for row in rows)
    print(
        f"{model}, {_control_name(label)}: {differing} of {matched} prompts differed",
        file=output,
    )


def run_demo(paths: list[Path], output: TextIO, pause: bool = False) -> None:
    records = [row for path in paths for row in read_jsonl(path)]
    qwen_rows = [row for row in records if str(row["model"]) == "Qwen/Qwen2.5-1.5B-Instruct"]
    example_rows = qwen_rows or records
    prompt_id, reference_row, swap_row, first = _choose_example(example_rows)

    print("=== 1. Prompt comparison ===", file=output)
    print(
        "Example prompt, picked by a fixed rule, see the table below for all prompts",
        file=output,
    )
    print(f"Prompt ID: {prompt_id}", file=output)
    print(f"Prompt text: {_prompt_text(prompt_id)}", file=output)
    print("FP16 output:", file=output)
    print(reference_row["output_text"], file=output)
    print("4bit output:", file=output)
    print(swap_row["output_text"], file=output)
    print(f"First differing token: {first + 1}", file=output)
    print(f"FP16 token: {reference_row['tokens'][first]}", file=output)
    print(f"4bit token: {swap_row['tokens'][first]}", file=output)
    qwen_reference = {
        str(row["prompt_id"]): row
        for row in example_rows
        if row["setup_label"] in {"fp16", "reference"} or str(row["setup_label"]).endswith("-fp16")
    }
    qwen_swap = {
        str(row["prompt_id"]): row for row in example_rows if "4bit" in str(row["setup_label"])
    }
    qwen_differing = sum(
        prompt in qwen_reference and qwen_reference[prompt]["output_text"] != row["output_text"]
        for prompt, row in qwen_swap.items()
    )
    print(f"4bit differed on {qwen_differing} of {len(qwen_swap)} prompts", file=output)
    _pause(pause)

    print("=== 2. Noise controls ===", file=output)
    by_model: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in records:
        by_model[str(row["model"])].append(row)
    for model, model_rows in sorted(by_model.items()):
        controls, reference = _control_rows(model_rows)
        labels = sorted(controls)
        for wanted in ("repeat", "repeat-batch", "cross-engine"):
            label = next((item for item in labels if wanted in item.lower()), wanted)
            _print_control(output, model, label, controls.get(label), reference)
    _pause(pause)

    results, skipped = evaluate_files(records, "same-hardware", None, load_exclusions())
    print("=== 3. Evaluation ===", file=output)
    print(
        "Model | Setup | Control type | Detection rate | False positive rate | "
        "Prompts needed | Sample size | Status",
        file=output,
    )
    for values in results.values():
        print(
            f"{values['model']} | {values['setup_label']} | {values['control_type']} | "
            f"{values['detection_rate']} | {values['false_positive_rate']} | "
            f"{values['prompts_needed']} | {values['sample_size']} | {values['status']}",
            file=output,
        )
    for reason in skipped:
        print(f"skipped: {reason.removeprefix('excluded: ')}", file=output)
    _pause(pause)

    print("=== 4. Dataset note ===", file=output)
    models = sorted({str(row["model"]) for row in records})
    gpus = sorted({str(row["gpu_type"]) for row in records})
    engines = sorted({str(row["engine_name"]) for row in records})
    print(f"Models: {'; '.join(models)}", file=output)
    print(f"GPU: {'; '.join(gpus)}", file=output)
    display_engines = ["vLLM" if engine.lower() == "vllm" else engine for engine in engines]
    print(f"Engines: {'; '.join(display_engines)}", file=output)
    print("Prompts per run: 40, except Qwen 8bit with 20", file=output)
    print("Dataset label: real-colab" if qwen_rows else "Dataset label: synthetic", file=output)
    print("Dataset version: 4" if qwen_rows else "Dataset version: fixture", file=output)
    print(
        "Two small models, one T4 GPU. See LIMITS.md."
        if qwen_rows
        else "Synthetic fixture. See LIMITS.md.",
        file=output,
    )
