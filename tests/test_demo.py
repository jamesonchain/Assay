from pathlib import Path

from typer.testing import CliRunner

from assay.cli import app

runner = CliRunner()
ROOT = Path(__file__).parent.parent


def test_demo_runs_on_real_data() -> None:
    result = runner.invoke(app, ["demo", "--data", str(ROOT / "data/groundtruth/qwen-colab.jsonl")])

    assert result.exit_code == 0, result.stdout
    assert "=== 1. Prompt comparison ===" in result.stdout
    assert "=== 2. Noise controls ===" in result.stdout
    assert "=== 3. Evaluation ===" in result.stdout
    assert "=== 4. Dataset note ===" in result.stdout
    assert "One model, one GPU, one swap type. See LIMITS.md." in result.stdout


def test_demo_runs_on_synthetic_fixture() -> None:
    result = runner.invoke(
        app, ["demo", "--data", str(ROOT / "data/groundtruth/synthetic_fixture.jsonl")]
    )

    assert result.exit_code == 0, result.stdout
    assert "=== 1. Prompt comparison ===" in result.stdout
    assert "=== 2. Noise controls ===" in result.stdout
    assert "=== 3. Evaluation ===" in result.stdout
    assert "=== 4. Dataset note ===" in result.stdout
