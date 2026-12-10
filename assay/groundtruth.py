from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Any

REQUIRED_FIELDS = {
    "model",
    "setup_label",
    "engine_name",
    "gpu_type",
    "batch_size",
    "prompt_id",
    "output_text",
    "tokens",
    "logprobs",
    "timestamp",
    "source_script",
}
CONTROL_LABELS = {
    "same-hardware": "control_same_hardware",
    "different-engine": "control_different_engine",
}
Result = dict[str, float | int | None | str]


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8") as handle:
        rows = [json.loads(line) for line in handle if line.strip()]
    for row in rows:
        row["_source_file"] = path.name
    return rows


def validate_records(records: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    for index, row in enumerate(records, start=1):
        missing = sorted(REQUIRED_FIELDS - row.keys())
        if missing:
            errors.append(f"row {index}: missing fields: {', '.join(missing)}")
        if "tokens" in row and not isinstance(row["tokens"], list):
            errors.append(f"row {index}: tokens must be a list")
        if (
            "logprobs" in row
            and row["logprobs"] is not None
            and not isinstance(row["logprobs"], list)
        ):
            errors.append(f"row {index}: logprobs must be a list or null")
    return errors


def data_warnings(records: list[dict[str, Any]]) -> list[str]:
    counts: dict[str, int] = defaultdict(int)
    for row in records:
        label = str(row.get("setup_label", "")).lower()
        if ("4bit" in label or "8bit" in label) and "quantization_verified" not in row:
            counts[f"{row.get('_source_file', '<memory>')}:{row.get('setup_label')}"] += 1
    return [
        f"{label}: {count} old unverified rows have no quantization_verified field"
        for label, count in sorted(counts.items())
    ]


def load_exclusions(
    path: Path = Path("data/groundtruth/EXCLUSIONS.json"),
) -> dict[tuple[str, str], str]:
    if not path.exists():
        return {}
    payload = json.loads(path.read_text(encoding="utf-8"))
    return {
        (str(item["source_file"]), str(item["setup_label"])): str(item["reason"])
        for item in payload.get("setups", [])
    }


def _match_percent(reference: str, candidate: str) -> float:
    return 100.0 if reference == candidate else 0.0


def _first_confident_prompt(
    reference: dict[str, str], candidate_rows: list[dict[str, Any]], noise_percent: float
) -> int | None:
    mismatches = 0
    for index, row in enumerate(candidate_rows, start=1):
        prompt_id = str(row["prompt_id"])
        mismatches += int(
            _match_percent(reference.get(prompt_id, ""), str(row["output_text"])) == 0.0
        )
        candidate_match_percent = 100 - mismatches / index * 100
        if index >= 3 and candidate_match_percent < noise_percent - 10:
            return index
    return None


def evaluate(
    records: list[dict[str, Any]],
    noise_mode: str = "same-hardware",
    noise_controls: list[str] | None = None,
) -> dict[str, dict[str, float | None | str]]:
    if noise_mode not in CONTROL_LABELS:
        raise ValueError("noise_mode must be 'same-hardware' or 'different-engine'")
    errors = validate_records(records)
    if errors:
        raise ValueError("invalid ground truth data: " + "; ".join(errors))
    by_label: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in records:
        by_label[str(row["setup_label"])].append(row)
    reference_label = "reference" if "reference" in by_label else "fp16"
    if reference_label not in by_label:
        return {}
    reference = {
        str(row["prompt_id"]): str(row["output_text"]) for row in by_label[reference_label]
    }
    reference_engines = {str(row["engine_name"]) for row in by_label[reference_label]}
    control_labels = noise_controls if noise_controls is not None else [CONTROL_LABELS[noise_mode]]
    control_rows = [row for label in control_labels for row in by_label.get(label, [])]
    control_matches = [
        _match_percent(reference[str(row["prompt_id"])], str(row["output_text"]))
        for row in control_rows
        if str(row["prompt_id"]) in reference
    ]
    noise_percent = sum(control_matches) / len(control_matches) if control_matches else None
    excluded = {reference_label, "control_same_hardware", "control_different_engine"}
    excluded.update(control_labels)
    results: dict[str, dict[str, float | None | str]] = {}
    for label in control_labels:
        control_engines = {str(row["engine_name"]) for row in by_label.get(label, [])}
        if not control_engines:
            control_kind = "unknown"
        elif control_engines <= reference_engines:
            control_kind = "same-engine"
        else:
            control_kind = "cross-engine"
        matches = [
            _match_percent(reference[str(row["prompt_id"])], str(row["output_text"]))
            for row in by_label.get(label, [])
            if str(row["prompt_id"]) in reference
        ]
        false_positive_rate = (
            sum(value < noise_percent - 10 for value in matches) / len(matches)
            if matches and noise_percent is not None
            else None
        )
        results[label] = {
            "detection_rate": None,
            "false_positive_rate": false_positive_rate,
            "prompts_needed": None,
            "noise_mode": noise_mode,
            "status": "ready" if noise_percent is not None else "inconclusive",
            "row_type": "control",
            "control_kind": control_kind,
        }
    for label, rows in by_label.items():
        if label in excluded:
            continue
        matches = [
            _match_percent(reference[str(row["prompt_id"])], str(row["output_text"]))
            for row in rows
            if str(row["prompt_id"]) in reference
        ]
        detected = (
            sum(value < noise_percent - 10 for value in matches) / len(matches)
            if matches and noise_percent is not None
            else None
        )
        needed = (
            _first_confident_prompt(reference, rows, noise_percent)
            if rows and noise_percent is not None
            else None
        )
        results[label] = {
            "detection_rate": detected,
            "false_positive_rate": (
                sum(value < noise_percent - 10 for value in control_matches) / len(control_matches)
                if control_matches and noise_percent is not None
                else None
            ),
            "prompts_needed": float(needed) if needed is not None else None,
            "noise_mode": noise_mode,
            "status": "ready" if noise_percent is not None else "inconclusive",
            "row_type": "swap",
            "control_kind": "not-applicable",
        }
    return results


def _reference_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        row
        for row in rows
        if (
            str(row["setup_label"]) == "reference"
            or str(row["setup_label"]) == "fp16"
            or str(row["setup_label"]).endswith("-fp16")
        )
    ]


def _control_kind(
    row: dict[str, Any], reference_engines: set[str], reference_batch_sizes: set[int]
) -> str:
    label = str(row["setup_label"])
    engine = str(row["engine_name"])
    lowered = label.lower()
    if "repeat-batch" in lowered:
        return "batch size"
    if "cross-engine" in lowered or label == "control_different_engine":
        display_engine = "vLLM" if engine.lower() == "vllm" else engine
        return f"cross engine {display_engine}"
    if "repeat" in lowered or label == "control_same_hardware":
        return "same engine"
    if engine not in reference_engines:
        display_engine = "vLLM" if engine.lower() == "vllm" else engine
        return f"cross engine {display_engine}"
    if int(row["batch_size"]) not in reference_batch_sizes:
        return "batch size"
    return "same engine"


def _is_control(row: dict[str, Any], reference_engines: set[str]) -> bool:
    label = str(row["setup_label"]).lower()
    return (
        "repeat-batch" in label
        or "repeat" in label
        or "cross-engine" in label
        or label in {"control_same_hardware", "control_different_engine"}
    )


def _is_swap(row: dict[str, Any]) -> bool:
    label = str(row["setup_label"]).lower()
    return "4bit" in label or "8bit" in label


def _evaluate_model(
    model: str,
    rows: list[dict[str, Any]],
    noise_mode: str,
    noise_controls: list[str] | None,
) -> tuple[dict[str, Result], list[str]]:
    references = _reference_rows(rows)
    if not references:
        return {}, [f"no fp16 reference for model {model}"]

    reference = {str(row["prompt_id"]): str(row["output_text"]) for row in references}
    reference_engines = {str(row["engine_name"]) for row in references}
    reference_batch_sizes = {int(row["batch_size"]) for row in references}
    controls = [row for row in rows if _is_control(row, reference_engines)]
    if noise_controls is not None:
        controls = [row for row in controls if str(row["setup_label"]) in noise_controls]
    elif noise_mode == "different-engine":
        controls = [
            row
            for row in controls
            if _control_kind(row, reference_engines, reference_batch_sizes).startswith(
                "cross engine"
            )
        ]
    else:
        controls = [
            row
            for row in controls
            if _control_kind(row, reference_engines, reference_batch_sizes)
            in {"same engine", "batch size"}
        ]

    control_matches = [
        _match_percent(reference[str(row["prompt_id"])], str(row["output_text"]))
        for row in controls
        if str(row["prompt_id"]) in reference
    ]
    noise_percent = sum(control_matches) / len(control_matches) if control_matches else None
    control_labels = {str(row["setup_label"]) for row in controls}
    results: dict[str, Result] = {}
    skipped: list[str] = []

    for row in rows:
        label = str(row["setup_label"])
        if label in control_labels:
            continue
        if row in references:
            continue
        if _is_control(row, reference_engines):
            matched = str(row["prompt_id"]) in reference
            if not matched:
                skipped.append(
                    f"model {model}, setup {label}: prompt {row['prompt_id']} "
                    f"has no matching fp16 reference for model {model}"
                )
            continue
        if not _is_swap(row):
            skipped.append(
                f"model {model}, setup {label}: setup label is not a reference, control, or swap"
            )
            continue
        candidate_rows = [candidate for candidate in rows if str(candidate["setup_label"]) == label]
        matches = [
            _match_percent(reference[str(candidate["prompt_id"])], str(candidate["output_text"]))
            for candidate in candidate_rows
            if str(candidate["prompt_id"]) in reference
        ]
        if not matches:
            skipped.append(
                f"model {model}, setup {label}: no matching prompt ids with fp16 reference"
            )
            continue
        detected = (
            sum(value < noise_percent - 10 for value in matches) / len(matches)
            if noise_percent is not None
            else None
        )
        needed = (
            _first_confident_prompt(
                reference,
                [
                    candidate
                    for candidate in candidate_rows
                    if str(candidate["prompt_id"]) in reference
                ],
                noise_percent,
            )
            if noise_percent is not None
            else None
        )
        results[label] = {
            "model": model,
            "setup_label": label,
            "row_type": "swap",
            "control_type": "not applicable",
            "detection_rate": detected,
            "false_positive_rate": (
                sum(value < noise_percent - 10 for value in control_matches) / len(control_matches)
                if noise_percent is not None and control_matches
                else None
            ),
            "prompts_needed": float(needed) if needed is not None else None,
            "sample_size": len(matches),
            "status": "ready" if noise_percent is not None else "inconclusive",
            "status_reason": (
                "measured noise controls used"
                if noise_percent is not None
                else f"no {noise_mode} noise control for model {model}"
            ),
        }

    all_control_rows = [row for row in rows if _is_control(row, reference_engines)]
    for label in sorted({str(row["setup_label"]) for row in all_control_rows}):
        label_rows = [row for row in all_control_rows if str(row["setup_label"]) == label]
        matches = [
            _match_percent(reference[str(row["prompt_id"])], str(row["output_text"]))
            for row in label_rows
            if str(row["prompt_id"]) in reference
        ]
        if not matches:
            skipped.append(
                f"model {model}, control {label}: no matching prompt ids with fp16 reference"
            )
            continue
        results[f"control:{label}"] = {
            "model": model,
            "setup_label": label,
            "row_type": "control",
            "control_type": _control_kind(label_rows[0], reference_engines, reference_batch_sizes),
            "detection_rate": None,
            "false_positive_rate": (
                sum(value < noise_percent - 10 for value in matches) / len(matches)
                if noise_percent is not None
                else None
            ),
            "prompts_needed": None,
            "sample_size": len(matches),
            "status": "ready" if noise_percent is not None else "inconclusive",
            "status_reason": (
                "measured noise controls used"
                if noise_percent is not None
                else f"no {noise_mode} noise control for model {model}"
            ),
        }
    if not results and not skipped:
        skipped.append(f"model {model}: no evaluable rows")
    return results, skipped


def evaluate_files(
    records: list[dict[str, Any]],
    noise_mode: str = "same-hardware",
    noise_controls: list[str] | None = None,
    exclusions: dict[tuple[str, str], str] | None = None,
) -> tuple[dict[str, Result], list[str]]:
    if noise_mode not in CONTROL_LABELS:
        raise ValueError("noise_mode must be 'same-hardware' or 'different-engine'")
    errors = validate_records(records)
    if errors:
        raise ValueError("invalid ground truth data: " + "; ".join(errors))
    skipped: list[str] = []
    exclusions = exclusions or {}
    kept_records: list[dict[str, Any]] = []
    reported_exclusions: set[tuple[str, str]] = set()
    for row in records:
        source_file = str(row.get("_source_file", "<memory>"))
        label = str(row["setup_label"])
        if (source_file, label) in exclusions:
            exclusion_key = (source_file, label)
            if exclusion_key not in reported_exclusions:
                skipped.append(
                    f"excluded: source {source_file}, setup {label}: {exclusions[exclusion_key]}"
                )
                reported_exclusions.add(exclusion_key)
        else:
            kept_records.append(row)

    collision_groups: dict[tuple[str, str, str], set[str]] = defaultdict(set)
    for row in kept_records:
        key = (str(row["model"]), str(row["setup_label"]), str(row["prompt_id"]))
        collision_groups[key].add(str(row.get("_source_file", "<memory>")))
    collision_keys = {key for key, sources in collision_groups.items() if len(sources) > 1}
    for model, label, prompt_id in sorted(collision_keys):
        sources = sorted(collision_groups[(model, label, prompt_id)])
        skipped.append(
            f"collision: model {model}, setup {label}, prompt {prompt_id} "
            f"appears in source files {', '.join(sources)}"
        )

    by_model: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in kept_records:
        key = (str(row["model"]), str(row["setup_label"]), str(row["prompt_id"]))
        if key not in collision_keys:
            by_model[str(row["model"])].append(row)

    results: dict[str, Result] = {}
    for model, rows in sorted(by_model.items()):
        model_results, model_skipped = _evaluate_model(model, rows, noise_mode, noise_controls)
        results.update({f"{model}:{key}": value for key, value in model_results.items()})
        skipped.extend(model_skipped)
    return results, skipped


def write_benchmarks(
    path: Path,
    results: dict[str, dict[str, float | None | str]],
    dataset_label: str,
    dataset_version: str,
    date: str,
    noise_mode: str,
    input_files: list[str] | None = None,
    row_count: int | None = None,
    skipped: list[str] | None = None,
) -> None:
    lines = [
        "# Benchmarks",
        "",
        f"Dataset: {dataset_label}",
        f"Dataset version: {dataset_version}",
        f"Date: {date}",
        f"Noise mode: {noise_mode}",
        *([f"Input files: {', '.join(input_files)}"] if input_files else []),
        *([f"Rows: {row_count}"] if row_count is not None else []),
        "",
    ]
    if not results:
        lines.append("No evaluable rows were found. No detection claim is made.")
    else:
        lines.extend(
            [
                "| Type | Model | Setup label | Control type | Detection rate | "
                "False positive rate | "
                "Prompts needed | Status |",
                "| --- | --- | --- | --- | ---: | ---: | ---: | --- |",
            ]
        )
        for label, values in results.items():
            lines.append(
                f"| {values['row_type']} | {values.get('model', '')} | "
                f"{values.get('setup_label', label)} | "
                f"{values.get('control_type', values.get('control_kind', ''))} | "
                f"{values['detection_rate']} | {values['false_positive_rate']} | "
                f"{values['prompts_needed']} | "
                f"{values['status']} |"
            )
    if skipped:
        lines.extend(["", "## Skipped rows"])
        lines.extend(f"* {reason}" for reason in skipped)
    if input_files and "qwen-extra-colab-v2.jsonl" in " ".join(input_files):
        lines.extend(
            [
                "",
                "The file `data/groundtruth/qwen-extra-colab.jsonl` is superseded by "
                "`data/groundtruth/qwen-extra-colab-v2.jsonl` and is not used here.",
                "",
                "For this same hardware evaluation, false positive rates on swap rows use "
                "same engine controls only. Cross engine controls are separate rows.",
            ]
        )
    lines.extend(
        [
            "",
            "## Teacher forced verification",
            "",
            "No teacher forced result is included in this file. When produced, its values come "
            "only from the recorded output rows and a reference model run. The result measures "
            "agreement with the reference argmax and the reference log probability of the "
            "recorded tokens. It does not prove model identity, serving intent, or that the "
            "reference model is correct.",
            "",
            "Limits include tokenizer differences, prompt formatting, output truncation, model "
            "version changes, and the trust placed in the reference model. A teacher forced "
            "score is not a universal threshold. It must be read with the recorded setup, "
            "noise controls, and skipped rows.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
