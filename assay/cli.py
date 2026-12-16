from __future__ import annotations

import asyncio
import json
from datetime import UTC, date, datetime
from pathlib import Path

import httpx
import typer
import uvicorn

from .audit import execute_audit
from .config import ConfigError, get_provider, load_provider_configs
from .demo import DEFAULT_DATA_FILES, run_demo
from .groundtruth import (
    data_warnings,
    evaluate_files,
    load_exclusions,
    read_jsonl,
    validate_records,
    write_benchmarks,
)
from .mock_server import create_mock_app, create_mock_provider_app
from .models import ProviderConfig, RequestSettings
from .prompts import sample_prompts
from .providers import OpenAICompatibleClient
from .scoreboard import write_scoreboard
from .store import AuditStore
from .verify import verify_files

app = typer.Typer(no_args_is_help=True)


@app.command("mock-provider")
def mock_provider(port: int = typer.Option(9100, min=1, max=65535)) -> None:
    """Run a local OpenAI-compatible synthetic mock provider."""
    uvicorn.run(create_mock_provider_app(), host="127.0.0.1", port=port)


@app.command()
def demo(
    paths: list[Path] = typer.Option(  # noqa: B008
        [], "--data", help="Ground truth JSONL file. Repeat this option."
    ),
    pause: bool = typer.Option(False, "--pause", help="Pause between sections for recording."),
) -> None:
    """Show a local ground truth comparison without network access."""
    try:
        run_demo(paths or DEFAULT_DATA_FILES, typer.get_text_stream("stdout"), pause)
    except (OSError, ValueError, StopIteration) as exc:
        raise typer.BadParameter(str(exc)) from exc


@app.command()
def sample(count: int = typer.Option(5), seed: int = typer.Option(0)) -> None:
    """Print a reproducible prompt sample."""
    for prompt in sample_prompts(count, seed):
        typer.echo(prompt.model_dump_json())


@app.command("demo-scoreboard")
def demo_scoreboard(
    scoreboard: Path = typer.Option(Path("scoreboard.json"), "--scoreboard"),  # noqa: B008
    prompts: int = typer.Option(8, min=1),
    seed: int = typer.Option(0),
) -> None:
    """Audit the local synthetic mock provider and write a demo scoreboard."""
    reference = ProviderConfig(
        name="reference", base_url="http://reference.local", model="synthetic-mock"
    )
    provider = ProviderConfig(
        name="demo-mock-provider",
        base_url="http://demo-mock-provider.local",
        model="synthetic-mock",
    )
    reference_http = httpx.AsyncClient(
        transport=httpx.ASGITransport(app=create_mock_app()), base_url=reference.base_url
    )
    provider_http = httpx.AsyncClient(
        transport=httpx.ASGITransport(app=create_mock_app()), base_url=provider.base_url
    )

    async def run() -> object:
        async with (
            reference_http,
            provider_http,
            OpenAICompatibleClient(reference, reference_http) as reference_client,
            OpenAICompatibleClient(provider, provider_http) as provider_client,
        ):
            return await execute_audit(
                reference_client,
                provider_client,
                sample_prompts(prompts, seed),
                RequestSettings(),
                baseline_runs=3,
                seed=seed,
            )

    execution = asyncio.run(run())
    timestamp = datetime.now(UTC).isoformat()
    row = {
        "provider": provider.name,
        "provider_type": "synthetic mock provider",
        "model": provider.model,
        "timestamp": timestamp,
        "audit_timestamp": timestamp,
        **execution.result.model_dump(),
    }
    write_scoreboard(scoreboard, [row])
    typer.echo(f"wrote synthetic mock provider audit to {scoreboard}")


def _run_one(
    configs: dict[str, object],
    provider_name: str,
    reference_name: str,
    prompt_count: int,
    database: str,
    seed: int,
) -> dict[str, object]:
    provider = get_provider(configs, provider_name)  # type: ignore[arg-type]
    reference = get_provider(configs, reference_name)  # type: ignore[arg-type]
    prompts = sample_prompts(prompt_count, seed)

    async def run() -> object:
        async with (
            OpenAICompatibleClient(reference) as reference_client,
            OpenAICompatibleClient(provider) as provider_client,
        ):
            return await execute_audit(
                reference_client, provider_client, prompts, RequestSettings(), 3, seed
            )

    execution = asyncio.run(run())
    result = execution.result.model_dump()
    raw = [json.dumps(record.response, sort_keys=True) for record in execution.provider_records]
    AuditStore(database).save(provider.name, provider.model, result, raw)
    return {"provider": provider.name, "model": provider.model, **result}


@app.command()
def audit(
    provider: str,
    reference: str = "reference",
    prompts: int = typer.Option(12),
    config: Path = typer.Option(Path("providers.yaml"), "--config"),  # noqa: B008
    database: str = typer.Option("assay.db", "--database"),
    seed: int = typer.Option(0),
) -> None:
    """Run an audit from a providers YAML file."""
    try:
        result = _run_one(
            load_provider_configs(config), provider, reference, prompts, database, seed
        )
    except ConfigError as exc:
        raise typer.BadParameter(str(exc)) from exc
    typer.echo(json.dumps(result, indent=2, default=str))


@app.command("run-scheduled")
def run_scheduled(
    config: Path = typer.Option(Path("providers.yaml"), "--config"),  # noqa: B008
    database: str = typer.Option("assay.db", "--database"),
    scoreboard: Path = typer.Option(Path("scoreboard.json"), "--scoreboard"),  # noqa: B008
    prompts: int = typer.Option(12),
    seed: int = typer.Option(0),
) -> None:
    """Audit every configured provider and write scoreboard JSON."""
    try:
        configs = load_provider_configs(config)
        rows = [
            _run_one(configs, name, "reference", prompts, database, seed)
            for name in configs
            if name != "reference"
        ]
    except ConfigError as exc:
        raise typer.BadParameter(str(exc)) from exc
    write_scoreboard(scoreboard, rows)
    typer.echo(f"wrote {len(rows)} provider results to {scoreboard}")


@app.command("evaluate")
def evaluate_dataset(
    paths: list[Path] = typer.Argument(..., help="One or more ground truth JSONL files"),  # noqa: B008
    noise_mode: str = typer.Option("same-hardware", help="same-hardware or different-engine"),
    noise_control: list[str] = typer.Option(  # noqa: B008
        [], "--noise-control", help="Setup label to use as a noise control. Repeat this option."
    ),
    dataset_label: str = typer.Option("unspecified"),
    dataset_version: str = typer.Option("unversioned"),
    benchmarks: Path = typer.Option(Path("BENCHMARKS.md"), "--benchmarks"),  # noqa: B008
) -> None:
    """Evaluate one or more labeled ground truth JSONL files by model."""
    try:
        records = [row for path in paths for row in read_jsonl(path)]
        results, skipped = evaluate_files(
            records,
            noise_mode,
            noise_control or None,
            load_exclusions(),
        )
    except (OSError, ValueError) as exc:
        raise typer.BadParameter(str(exc)) from exc
    typer.echo(
        "Model | Setup | Control type | Detection rate | False positive rate | "
        "Prompts needed | Sample size | Status"
    )
    for warning in data_warnings(records):
        typer.echo(f"warning: {warning}")
    for _key, values in results.items():
        typer.echo(
            f"{values['model']} | {values['setup_label']} | {values['control_type']} | "
            f"{values['detection_rate']} | {values['false_positive_rate']} | "
            f"{values['prompts_needed']} | {values['sample_size']} | {values['status']}"
        )
        if values["status"] != "ready":
            typer.echo(
                f"inconclusive: {values['model']} {values['setup_label']}: "
                f"{values['status_reason']}"
            )
    for reason in skipped:
        prefix = "warning" if reason.startswith("warning:") else "skipped"
        typer.echo(f"{prefix}: {reason.removeprefix('warning: ').removeprefix('excluded: ')}")
    if not results and not skipped:
        typer.echo("skipped: no rows were found in the input files")
    write_benchmarks(
        benchmarks,
        results,
        dataset_label,
        dataset_version,
        date.today().isoformat(),
        noise_mode,
        [str(path) for path in paths],
        len(records),
        skipped,
    )


@app.command("validate-data")
def validate_data(path: Path = typer.Argument(..., help="Ground truth JSONL file")) -> None:  # noqa: B008
    """Validate the documented ground truth JSONL format."""
    try:
        records = read_jsonl(path)
    except (OSError, ValueError) as exc:
        raise typer.BadParameter(str(exc)) from exc
    errors = validate_records(records)
    for warning in data_warnings(records):
        typer.echo(f"warning: {warning}")
    if errors:
        for error in errors:
            typer.echo(error, err=True)
        raise typer.Exit(code=1)
    typer.echo(f"valid: {len(records)} rows")


@app.command("verify")
def verify_command(
    paths: list[Path] = typer.Argument(..., help="One or more ground truth JSONL files"),  # noqa: B008
    model: str = typer.Option("Qwen/Qwen2.5-1.5B-Instruct", "--model", help="Reference model name"),
    prompt_pool: Path | None = typer.Option(None, "--prompt-pool"),  # noqa: B008
    output: Path = typer.Option(Path("teacher-forced.json"), "--output"),  # noqa: B008
) -> None:
    """Verify recorded outputs with teacher forced reference scoring."""
    try:
        results, skipped = verify_files(paths, model, prompt_pool)
    except (OSError, ValueError, RuntimeError) as exc:
        raise typer.BadParameter(str(exc)) from exc
    typer.echo(
        "Setup | Agreement mean | Agreement spread | Logprob mean | Logprob spread | Sample size"
    )
    for setup, values in results.items():
        typer.echo(
            f"{setup} | {values['agreement_mean']} | {values['agreement_spread']} | "
            f"{values['logprob_mean']} | {values['logprob_spread']} | {values['sample_size']}"
        )
    for reason in skipped:
        typer.echo(f"skipped: {reason}")
    output.write_text(
        json.dumps({"model": model, "setups": results, "skipped": skipped}, indent=2) + "\n",
        encoding="utf-8",
    )
    typer.echo(f"wrote {output}")
