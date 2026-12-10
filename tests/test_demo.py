from pathlib import Path

from typer.testing import CliRunner

from assay.cli import app

runner = CliRunner()
ROOT = Path(__file__).parent.parent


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
