import json
from pathlib import Path

from typer.testing import CliRunner

from assay.cli import app
from assay.groundtruth import (
    data_warnings,
    evaluate,
    evaluate_files,
    read_jsonl,
    validate_records,
    write_benchmarks,
)

FIXTURE = Path("data/groundtruth/synthetic_fixture.jsonl")


def test_synthetic_groundtruth_detects_changed_setup() -> None:
    records = read_jsonl(FIXTURE)
    assert validate_records(records) == []
    result = evaluate(records, "same-hardware")
    assert result["4bit"]["detection_rate"] == 1.0
    assert result["4bit"]["false_positive_rate"] == 0.0
    assert result["4bit"]["prompts_needed"] == 3.0


def test_missing_control_is_inconclusive() -> None:
    records = [row for row in read_jsonl(FIXTURE) if row["setup_label"] != "control_same_hardware"]
    result = evaluate(records, "same-hardware")
    assert result["4bit"]["status"] == "inconclusive"
    assert result["4bit"]["detection_rate"] is None


def test_named_controls_make_colab_style_records_ready() -> None:
    records = read_jsonl(FIXTURE)
    records = [
        {**row, "setup_label": "repeat-run"}
        if row["setup_label"] == "control_same_hardware"
        else row
        for row in records
    ]
    result = evaluate(records, "same-hardware", ["repeat-run"])

    assert result["4bit"]["status"] == "ready"


def test_missing_named_control_is_inconclusive() -> None:
    records = read_jsonl(FIXTURE)
    result = evaluate(records, "same-hardware", ["fp16-repeat-1"])

    assert result["4bit"]["status"] == "inconclusive"


def test_each_control_has_its_own_false_positive_row() -> None:
    records = read_jsonl(FIXTURE)
    result = evaluate(records, "same-hardware", ["control_same_hardware"])

    control = result["control_same_hardware"]
    assert control["row_type"] == "control"
    assert control["detection_rate"] is None
    assert control["false_positive_rate"] == 0.0


def test_controls_are_reported_as_same_or_cross_engine() -> None:
    records = read_jsonl(FIXTURE)
    result = evaluate(
        records,
        "same-hardware",
        ["control_same_hardware", "control_different_engine"],
    )

    assert result["control_same_hardware"]["control_kind"] == "same-engine"
    assert result["control_different_engine"]["control_kind"] == "cross-engine"
    assert result["4bit"]["control_kind"] == "not-applicable"


def test_evaluate_cli_accepts_repeated_noise_controls(tmp_path: Path) -> None:
    output = tmp_path / "BENCHMARKS.md"
    result = CliRunner().invoke(
        app,
        [
            "evaluate",
            str(FIXTURE),
            "--noise-control",
            "control_same_hardware",
            "--noise-control",
            "control_different_engine",
            "--benchmarks",
            str(output),
        ],
    )

    assert result.exit_code == 0, result.stdout
    assert "control_same_hardware" in result.stdout
    assert "control_different_engine" in result.stdout


def test_benchmarks_writer_is_explicit(tmp_path: Path) -> None:
    path = tmp_path / "BENCHMARKS.md"
    write_benchmarks(path, {}, "synthetic", "1", "2026-12-04", "same-hardware")
    assert "No evaluable rows" in path.read_text(encoding="utf-8")


def test_multi_file_evaluation_groups_two_models() -> None:
    rows = read_jsonl(FIXTURE)
    second_model = [{**row, "model": "synthetic/second"} for row in rows]

    results, skipped = evaluate_files(rows + second_model)

    assert skipped == []
    assert results["synthetic/model:4bit"]["model"] == "synthetic/model"
    assert results["synthetic/second:4bit"]["model"] == "synthetic/second"


def test_multi_file_evaluation_uses_reference_from_second_file() -> None:
    rows = read_jsonl(FIXTURE)
    candidates = [row for row in rows if row["setup_label"] != "reference"]
    references = [row for row in rows if row["setup_label"] == "reference"]

    results, skipped = evaluate_files(candidates + references)

    assert skipped == []
    assert results["synthetic/model:4bit"]["status"] == "ready"


def test_multi_file_evaluation_reports_missing_reference() -> None:
    rows = [row for row in read_jsonl(FIXTURE) if row["setup_label"] != "reference"]

    results, skipped = evaluate_files(rows)

    assert results == {}
    assert skipped == ["no fp16 reference for model synthetic/model"]


def test_multi_file_evaluation_reports_cross_engine_control() -> None:
    rows = read_jsonl(FIXTURE)
    rows = [
        {**row, "setup_label": "control-cross-engine-vllm", "engine_name": "vllm"}
        if row["setup_label"] == "control_different_engine"
        else row
        for row in rows
    ]

    results, skipped = evaluate_files(rows)

    assert skipped == []
    control = results["synthetic/model:control:control-cross-engine-vllm"]
    assert control["control_type"] == "cross engine vLLM"
    assert control["sample_size"] == 4


def test_evaluate_cli_never_silently_skips_missing_reference(tmp_path: Path) -> None:
    path = tmp_path / "missing-reference.jsonl"
    rows = [row for row in read_jsonl(FIXTURE) if row["setup_label"] != "reference"]
    path.write_text("\n".join(json.dumps(row) for row in rows) + "\n")

    result = CliRunner().invoke(
        app, ["evaluate", str(path), "--benchmarks", str(tmp_path / "BENCHMARKS.md")]
    )

    assert result.exit_code == 0
    assert "skipped: no fp16 reference for model synthetic/model" in result.stdout


def test_quantization_warning_is_synthetic() -> None:
    rows = read_jsonl(FIXTURE)
    rows[0]["setup_label"] = "synthetic-4bit"
    assert "quantization_verified field" in data_warnings(rows)[0]


def test_excluded_setup_is_reported_and_skipped() -> None:
    rows = read_jsonl(FIXTURE)
    rows = [
        {**row, "model": "synthetic/TinyLlama", "setup_label": "tinyllama-4bit"} for row in rows
    ]
    results, skipped = evaluate_files(
        rows,
        exclusions={("synthetic_fixture.jsonl", "tinyllama-4bit"): "synthetic exclusion reason"},
    )

    assert not any(value["setup_label"] == "tinyllama-4bit" for value in results.values())
    assert (
        "excluded: source synthetic_fixture.jsonl, setup tinyllama-4bit: synthetic exclusion reason"
    ) in skipped


def test_same_setup_from_two_files_reports_synthetic_collision(tmp_path: Path) -> None:
    rows = read_jsonl(FIXTURE)
    first = tmp_path / "first.jsonl"
    second = tmp_path / "second.jsonl"
    first.write_text("\n".join(json.dumps(row) for row in rows) + "\n")
    second.write_text("\n".join(json.dumps(row) for row in rows) + "\n")

    records = read_jsonl(first) + read_jsonl(second)
    _results, skipped = evaluate_files(records)

    assert any(
        "collision: model synthetic/model, setup 4bit, prompt p001" in item for item in skipped
    )


def test_tinyllama_style_labels_are_classified_as_synthetic_controls() -> None:
    rows = read_jsonl(FIXTURE)
    renamed = []
    for row in rows:
        label = row["setup_label"]
        if label == "reference":
            renamed.append({**row, "model": "synthetic/TinyLlama", "setup_label": "tinyllama-fp16"})
        elif label == "control_same_hardware":
            renamed.append(
                {**row, "model": "synthetic/TinyLlama", "setup_label": "tinyllama-fp16-repeat-1"}
            )
        elif label == "control_different_engine":
            renamed.append(
                {
                    **row,
                    "model": "synthetic/TinyLlama",
                    "setup_label": "tinyllama-fp16-repeat-batch-8",
                    "batch_size": 8,
                }
            )
        elif label == "4bit":
            renamed.append({**row, "model": "synthetic/TinyLlama", "setup_label": "tinyllama-4bit"})
        else:
            renamed.append({**row, "model": "synthetic/TinyLlama"})
    cross_engine = [
        {
            **row,
            "setup_label": "tinyllama-cross-engine-vllm",
            "engine_name": "vllm",
        }
        for row in renamed
        if row["setup_label"] == "tinyllama-fp16-repeat-batch-8"
    ]

    results, skipped = evaluate_files(renamed + cross_engine)

    assert skipped == []
    assert results["synthetic/TinyLlama:tinyllama-4bit"]["status"] == "ready"
    assert results["synthetic/TinyLlama:control:tinyllama-fp16-repeat-1"]["control_type"] == (
        "same engine"
    )
    assert (
        results["synthetic/TinyLlama:control:tinyllama-fp16-repeat-batch-8"]["control_type"]
        == "batch size"
    )
    assert (
        results["synthetic/TinyLlama:control:tinyllama-cross-engine-vllm"]["control_type"]
        == "cross engine vLLM"
    )
    assert "synthetic/TinyLlama:tinyllama-fp16-repeat-1" not in results
