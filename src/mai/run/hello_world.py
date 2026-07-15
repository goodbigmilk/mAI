from __future__ import annotations

import typer

from mai.agents.default import DefaultAgent
from mai.environments.local import LocalEnvironment
from mai.models.model import Model

app = typer.Typer()


@app.command()
def main(task: str = "Write a hello world program") -> None:
    agent = DefaultAgent(
        model=Model(),
        env=LocalEnvironment(),
    )
    typer.echo(f"Scaffold ready. Set your Zhipu API key before running tasks like: {task}")
    typer.echo(f"Agent: {agent.__class__.__name__}")


if __name__ == "__main__":
    app()
