"""signal-audit CLI."""
from __future__ import annotations

from pathlib import Path

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from .llm import build_default_client
from .pipeline import review
from .tracker import Tracker

console = Console()
ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_DB = ROOT / "data" / "tracker.sqlite"
DEFAULT_REPORTS = ROOT / "reports"

BAND_STYLE = {
    "clean": "bold green", "minor": "cyan", "caution": "yellow",
    "risky": "red", "reject": "bold red",
}


@click.group()
def main() -> None:
    """signal-audit — multi-agent trading-signal risk auditor."""


@main.command()
@click.argument("source", type=click.Path(exists=True, dir_okay=False, path_type=Path))
@click.option("--seed", default=None)
@click.option("--db", default=str(DEFAULT_DB))
@click.option("--reports-dir", default=str(DEFAULT_REPORTS))
def audit(source: Path, seed: str | None, db: str, reports_dir: str) -> None:
    """Audit a trading signal JSON."""
    seed_name = seed or source.stem
    client = build_default_client()
    tracker = Tracker(db)
    try:
        report, path = review(source, seed_name, client, tracker, Path(reports_dir))
    finally:
        tracker.close()
    style = BAND_STYLE[report.band]
    console.print(Panel.fit(
        f"[bold]{report.signal.asset}[/bold] · {report.signal.side.upper()}  "
        f"score=[{style}]{report.score}[/{style}]  "
        f"band=[{style}]{report.band}[/{style}]  "
        f"findings={len(report.findings)}",
        title="audit complete",
        border_style=style,
    ))
    console.print(f"report → [bold]{path}[/bold]")


@main.command()
@click.option("--db", default=str(DEFAULT_DB))
def stats(db: str) -> None:
    """Show tracker totals + per-agent breakdown."""
    tracker = Tracker(db)
    try:
        totals = tracker.totals()
        per_agent = tracker.per_agent()
    finally:
        tracker.close()
    t = Table(title="totals", show_header=True, header_style="bold cyan")
    t.add_column("metric")
    t.add_column("value", justify="right")
    t.add_row("LLM calls", str(totals["calls"]))
    t.add_row("Pipeline runs", str(totals["runs"]))
    t.add_row("Prompt tokens", f"{totals['prompt_tokens']:,}")
    t.add_row("Completion tokens", f"{totals['completion_tokens']:,}")
    t.add_row("Total tokens", f"{totals['total_tokens']:,}")
    t.add_row("Total duration", f"{totals['duration_ms'] / 1000:.2f}s")
    console.print(t)
    a = Table(title="per agent", show_header=True, header_style="bold cyan")
    a.add_column("agent")
    a.add_column("calls", justify="right")
    a.add_column("tokens", justify="right")
    a.add_column("avg ms", justify="right")
    for r in per_agent:
        a.add_row(r["agent"], str(r["calls"]),
                  f"{r['tokens'] or 0:,}", f"{(r['avg_ms'] or 0):.1f}")
    console.print(a)


@main.command()
@click.option("--db", default=str(DEFAULT_DB))
@click.option("--limit", default=10)
def runs(db: str, limit: int) -> None:
    """Recent pipeline runs."""
    tracker = Tracker(db)
    try:
        rows = tracker.recent_runs(limit)
    finally:
        tracker.close()
    t = Table(title=f"recent runs (last {limit})", show_header=True,
              header_style="bold cyan")
    t.add_column("seed")
    t.add_column("asset")
    t.add_column("side")
    t.add_column("H/M/L", justify="right")
    t.add_column("score", justify="right")
    t.add_column("band")
    t.add_column("ms", justify="right")
    for r in rows:
        b = r["band"]
        t.add_row(
            r["seed"], r["asset"] or "—", r["side"] or "—",
            f"{r['severity_high']}/{r['severity_medium']}/{r['severity_low']}",
            str(r["score"]),
            f"[{BAND_STYLE.get(b, 'white')}]{b}[/{BAND_STYLE.get(b, 'white')}]",
            str(r["duration_ms"]),
        )
    console.print(t)


if __name__ == "__main__":
    main()
