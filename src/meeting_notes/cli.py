"""Command-line interface (Typer). ``meeting-notes --help``"""

from __future__ import annotations

import asyncio
import json
import sys
from collections.abc import Coroutine
from pathlib import Path
from typing import Annotated, Any, TypeVar

import typer
from rich.console import Console
from rich.markdown import Markdown
from rich.table import Table

from meeting_notes import __version__
from meeting_notes.config import get_settings
from meeting_notes.core import AppError, configure_logging
from meeting_notes.core.llm import CHAT_PROVIDERS, PROVIDER_ALIASES
from meeting_notes.service import MeetingNotesService

T = TypeVar("T")

app = typer.Typer(help="Meeting Notes AI - structured meeting recaps with local or cloud LLMs.", no_args_is_help=True)
console = Console()
err = Console(stderr=True)

NotesArg = Annotated[Path, typer.Argument(help="Notes file, or '-' to read stdin", allow_dash=True)]
ModelOpt = Annotated[str | None, typer.Option("--model", "-m", help="provider:model, e.g. anthropic:claude-sonnet-5-5")]


def _read(path: Path) -> str:
    return sys.stdin.read() if str(path) == "-" else path.read_text(encoding="utf-8")


def _service() -> MeetingNotesService:
    settings = get_settings()
    configure_logging(settings)
    return MeetingNotesService.from_settings(settings)


def _run(coro: Coroutine[Any, Any, T]) -> T:
    try:
        return asyncio.run(coro)
    except AppError as exc:
        err.print(f"[red]Error:[/red] {exc.message}")
        raise typer.Exit(code=2) from exc


@app.command()
def summarize(
    notes: NotesArg,
    model: ModelOpt = None,
    email: Annotated[bool, typer.Option(help="Also draft a follow-up email")] = False,
    output: Annotated[str, typer.Option("--output", "-o", help="markdown | json")] = "markdown",
) -> None:
    """Summarise meeting notes into decisions, action items, risks and open questions."""
    svc = _service()
    res = _run(svc.summarize(_read(notes), model))
    if output == "json":
        console.print_json(res.model_dump_json())
    else:
        console.print(Markdown(res.markdown))
        err.print(f"[dim]{res.model} · {res.metrics.latency_ms} ms · {res.metrics.total_tokens} tokens[/dim]")
    if email:
        mail = _run(svc.draft_email(res.recap, model)).email
        console.rule("Follow-up email")
        console.print(f"[bold]Subject:[/bold] {mail.subject}\n\n{mail.body}")


@app.command()
def compare(
    notes: NotesArg,
    models: Annotated[list[str], typer.Option("--model", "-m", help="Repeat for each model to compare")],
    save: Annotated[Path | None, typer.Option(help="Write all results as JSON")] = None,
) -> None:
    """Run the same notes through several models side by side."""
    res = _run(_service().compare(_read(notes), models))
    table = Table("Model", "OK", "Latency (ms)", "Tokens", "Decisions", "Actions", "Error")
    for r in res.results:
        table.add_row(
            r.model, "✅" if r.ok else "❌", str(r.metrics.latency_ms), str(r.metrics.total_tokens),
            str(len(r.recap.decisions)) if r.recap else "-", str(len(r.recap.action_items)) if r.recap else "-",
            (r.error or "")[:60],
        )  # fmt: skip
    console.print(table)
    if save:
        save.write_text(res.model_dump_json(indent=2))
        err.print(f"Saved to {save}")


@app.command(name="eval")
def run_eval(
    cases: Annotated[Path, typer.Argument(help="JSONL eval cases")] = Path("evals/cases.jsonl"),
    model: ModelOpt = None,
) -> None:
    """Score a model against a golden set (owner/decision/keyword checks). Exit 1 below threshold."""
    from meeting_notes.evals import load_cases, run_suite

    report = _run(run_suite(_service(), load_cases(cases), model))
    console.print_json(json.dumps(report))
    if report["pass_rate"] < report["threshold"]:
        raise typer.Exit(code=1)


@app.command()
def serve(
    host: Annotated[str | None, typer.Option()] = None,
    port: Annotated[int | None, typer.Option()] = None,
    reload: bool = False,
) -> None:
    """Start the HTTP API (OpenAPI docs at /docs)."""
    import uvicorn

    s = get_settings()
    uvicorn.run(
        "meeting_notes.api:create_app", factory=True, host=host or s.api.host, port=port or s.api.port, reload=reload
    )


@app.command()
def providers() -> None:
    """List supported providers and aliases."""
    console.print("Providers: " + ", ".join(CHAT_PROVIDERS))
    console.print("Aliases:   " + ", ".join(f"{k}->{v}" for k, v in PROVIDER_ALIASES.items()))
    console.print(f"Default:   {get_settings().model}")


@app.command()
def version() -> None:
    """Print the version."""
    console.print(__version__)


if __name__ == "__main__":
    app()
