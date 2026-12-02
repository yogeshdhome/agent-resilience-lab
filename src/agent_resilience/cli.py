"""CLI for the local receipt experiment."""

import json
from pathlib import Path
import sqlite3

import typer
from pydantic import ValidationError

from .model import Experiment
from .receipt import run

app = typer.Typer(add_completion=False)


@app.command()
def experiment(config: Path) -> None:
    """Run one synthetic receipt experiment using CONFIG."""
    try:
        if not config.is_file():
            raise ValueError("config must be a regular file")
        with config.open("rb") as stream:
            payload = stream.read(4097)
        if len(payload) > 4096:
            raise ValueError("config exceeds 4096 bytes")
        definition = Experiment.model_validate_json(payload)
    except (OSError, ValueError, ValidationError) as exc:
        typer.echo(json.dumps({"status": "invalid_config", "error": type(exc).__name__}))
        raise typer.Exit(2) from None

    try:
        result = run(definition)
    except (OSError, sqlite3.Error) as exc:
        typer.echo(json.dumps({"status": "harness_error", "error": type(exc).__name__}))
        raise typer.Exit(2) from None

    typer.echo(json.dumps(result))
    if result["status"] != "valid":
        raise typer.Exit(2)
    if result["outcome"] == "violation":
        raise typer.Exit(1)


def main() -> None:
    app()


if __name__ == "__main__":
    main()
