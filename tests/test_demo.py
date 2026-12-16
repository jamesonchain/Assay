import json
from pathlib import Path

from typer.testing import CliRunner

from assay.cli import app
from assay.scoreboard import audit_id_hash

runner = CliRunner()
ROOT = Path(__file__).parent.parent


def test_demo_scoreboard_writes_synthetic_mock_audit(tmp_path: Path) -> None:
    scoreboard = tmp_path / "scoreboard.json"

    result = runner.invoke(app, ["demo-scoreboard", "--scoreboard", str(scoreboard)])

    assert result.exit_code == 0, result.stdout
    rows = json.loads(scoreboard.read_text(encoding="utf-8"))
    assert len(rows) == 1
    row = rows[0]
    assert row["provider"] == "demo-mock-provider"
    assert row["provider_type"] == "synthetic mock provider"
    assert row["verdict"] == "consistent"
    assert row["timestamp"]
    assert row["audit_id_hash"] == audit_id_hash(row)


def test_demo_runs_on_real_data() -> None:
    result = runner.invoke(app, ["demo"])

    assert result.exit_code == 0, result.stdout
    assert "=== 1. Prompt comparison ===" in result.stdout
    assert "=== 2. Noise controls ===" in result.stdout
    assert "=== 3. Evaluation ===" in result.stdout
    assert "=== 4. Dataset note ===" in result.stdout
    assert "Two small models, one T4 GPU. See LIMITS.md." in result.stdout
    assert "Prompt ID: p010" in result.stdout
    assert "Prompt text: Synthetic reasoning prompt 10" in result.stdout
    assert "4bit differed on 40 of 40 prompts" in result.stdout
    assert "TinyLlama/TinyLlama-1.1B-Chat-v1.0 | tinyllama-4bit" in result.stdout
    assert "skipped: source qwen-extra-colab-v2.jsonl" in result.stdout


def test_demo_runs_on_synthetic_fixture() -> None:
    result = runner.invoke(
        app, ["demo", "--data", str(ROOT / "data/groundtruth/synthetic_fixture.jsonl")]
    )

    assert result.exit_code == 0, result.stdout
    assert "=== 1. Prompt comparison ===" in result.stdout
    assert "=== 2. Noise controls ===" in result.stdout
    assert "=== 3. Evaluation ===" in result.stdout
    assert "=== 4. Dataset note ===" in result.stdout
    assert "Synthetic fixture. See LIMITS.md." in result.stdout
