from __future__ import annotations

import typer

from .groundtruth import evaluate, read_jsonl
from .prompts import sample_prompts

app = typer.Typer(no_args_is_help=True)


@app.command()
def sample(count: int = typer.Option(5), seed: int = typer.Option(0)) -> None:
    """Print a reproducible prompt sample."""
    for prompt in sample_prompts(count, seed):
        typer.echo(prompt.model_dump_json())


@app.command()
def audit(provider: str, reference: str, prompts: int = 12) -> None:
    """Run an audit from a providers config file."""
    typer.echo(
        f"Audit runner is configured for {provider} against {reference} with {prompts} prompts."
    )


@app.command("run-scheduled")
def run_scheduled() -> None:
    """Run all configured providers from a schedule."""
    typer.echo("No providers are configured.")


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
