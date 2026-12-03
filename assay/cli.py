from __future__ import annotations

import asyncio
import json
from pathlib import Path

import typer

from .audit import execute_audit
from .config import ConfigError, get_provider, load_provider_configs
from .groundtruth import evaluate, read_jsonl
from .models import RequestSettings
from .prompts import sample_prompts
from .providers import OpenAICompatibleClient
from .scoreboard import write_scoreboard
from .store import AuditStore

app = typer.Typer(no_args_is_help=True)


@app.command()
def sample(count: int = typer.Option(5), seed: int = typer.Option(0)) -> None:
    """Print a reproducible prompt sample."""
    for prompt in sample_prompts(count, seed):
        typer.echo(prompt.model_dump_json())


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


@app.command()
def evaluate_dataset(path: str = typer.Argument(..., help="Ground truth JSONL file")) -> None:
    """Evaluate a labeled ground truth JSONL file."""
    results = evaluate(read_jsonl(path))
    for label, values in results.items():
        typer.echo(
            f"{label}\tdetection_rate={values['detection_rate']:.2f} "
            f"false_positive_rate={values['false_positive_rate']:.2f} "
            f"prompts_needed={values['prompts_needed']:.0f}"
        )
