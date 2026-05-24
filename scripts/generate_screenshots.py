"""Hero screenshots: rich.Console record → SVG → PNG via cairosvg."""
from __future__ import annotations

import sys
from pathlib import Path

import cairosvg
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from signal_auditor.tracker import Tracker  # noqa: E402

DB = ROOT / "data" / "tracker.sqlite"
IMG_DIR = ROOT / "docs" / "images"

BAND_STYLE = {
    "clean": "bold green",
    "minor": "cyan",
    "caution": "yellow",
    "risky": "red",
    "reject": "bold red",
}


def export(cons: Console, name: str, title: str) -> None:
    svg = cons.export_svg(title=title)
    svg_path = IMG_DIR / f"{name}.svg"
    png_path = IMG_DIR / f"{name}.png"
    svg_path.write_text(svg)
    cairosvg.svg2png(url=str(svg_path), write_to=str(png_path), output_width=1400)
    print(f"  · {png_path.relative_to(ROOT)}")


def shot_monitor(tracker: Tracker) -> None:
    cons = Console(record=True, width=110, force_terminal=True, color_system="truecolor")
    runs = tracker.recent_runs(10)
    target = next((r for r in runs if r["seed"] == "mimo_vault_long"), runs[0])
    band = target["band"]
    style = BAND_STYLE[band]

    cons.print()
    cons.rule(f"[bold]signal-audit[/bold] · live audit · seed=[cyan]{target['seed']}[/cyan]")
    cons.print()
    panel_text = Text()
    panel_text.append("asset     ", style="dim")
    panel_text.append(f"{target['asset']}\n", style="bold white")
    panel_text.append("side      ", style="dim")
    panel_text.append(f"{target['side']}\n", style="bold white")
    panel_text.append("score     ", style="dim")
    panel_text.append(f"{target['score']} / 100\n", style=style)
    panel_text.append("band      ", style="dim")
    panel_text.append(f"{band}\n", style=style)
    panel_text.append("findings  ", style="dim")
    panel_text.append(
        f"{target['severity_high']} high · {target['severity_medium']} medium · "
        f"{target['severity_low']} low\n",
        style="white",
    )
    panel_text.append("duration  ", style="dim")
    panel_text.append(f"{target['duration_ms']} ms", style="white")
    cons.print(Panel(panel_text, title="audit complete", border_style=style, width=80))
    cons.print()
    cons.print("[dim]report →[/dim] [bold]reports/mimo_vault_long.md[/bold]")
    cons.print()
    export(cons, "01_monitor", "signal-audit · monitor")


def shot_tokens(tracker: Tracker) -> None:
    cons = Console(record=True, width=110, force_terminal=True, color_system="truecolor")
    totals = tracker.totals()
    cons.print()
    cons.rule("[bold]signal-audit stats[/bold] · totals")
    cons.print()
    t = Table(show_header=True, header_style="bold cyan")
    t.add_column("metric", width=24)
    t.add_column("value", justify="right")
    t.add_row("LLM agent calls", f"{totals['calls']}")
    t.add_row("Pipeline runs", f"{totals['runs']}")
    t.add_row("Prompt tokens", f"{totals['prompt_tokens']:,}")
    t.add_row("Completion tokens", f"{totals['completion_tokens']:,}")
    t.add_row("Total tokens", f"[bold]{totals['total_tokens']:,}[/bold]")
    t.add_row("Wall duration", f"{totals['duration_ms'] / 1000:.2f}s")
    cons.print(t)
    cons.print()
    cons.print(
        "[dim]every agent call (parser, rule_auditor, market_ctx, reasoner, synth) "
        "is logged to[/dim] [bold]data/tracker.sqlite[/bold]"
    )
    cons.print()
    export(cons, "02_tokens", "signal-audit stats · totals")


def shot_agents(tracker: Tracker) -> None:
    cons = Console(record=True, width=110, force_terminal=True, color_system="truecolor")
    rows = tracker.per_agent()
    cons.print()
    cons.rule("[bold]signal-audit stats[/bold] · per agent")
    cons.print()
    t = Table(show_header=True, header_style="bold cyan")
    t.add_column("agent", width=18)
    t.add_column("calls", justify="right")
    t.add_column("tokens", justify="right")
    t.add_column("avg ms", justify="right")
    for r in rows:
        t.add_row(
            r["agent"], str(r["calls"]),
            f"{r['tokens'] or 0:,}", f"{(r['avg_ms'] or 0):.1f}",
        )
    cons.print(t)
    cons.print()
    cons.print(
        "[dim]Pipeline:[/dim]  parser  →  rule_auditor  →  market_ctx  →  reasoner  →  synth"
    )
    cons.print()
    export(cons, "03_agents", "signal-audit stats · per agent")


def shot_runs(tracker: Tracker) -> None:
    cons = Console(record=True, width=130, force_terminal=True, color_system="truecolor")
    rows = tracker.recent_runs(10)
    cons.print()
    cons.rule(f"[bold]signal-audit runs[/bold] · last {len(rows)}")
    cons.print()
    t = Table(show_header=True, header_style="bold cyan")
    t.add_column("seed", width=22)
    t.add_column("asset", width=12)
    t.add_column("side", width=6)
    t.add_column("H/M/L", justify="right")
    t.add_column("score", justify="right")
    t.add_column("band")
    t.add_column("ms", justify="right")
    for r in rows:
        b = r["band"]
        t.add_row(
            r["seed"],
            r["asset"] or "—",
            r["side"] or "—",
            f"{r['severity_high']}/{r['severity_medium']}/{r['severity_low']}",
            str(r["score"]),
            f"[{BAND_STYLE[b]}]{b}[/{BAND_STYLE[b]}]",
            str(r["duration_ms"]),
        )
    cons.print(t)
    cons.print()
    export(cons, "04_runs", "signal-audit runs")


def shot_brief() -> None:
    """Render a styled excerpt of the Mimo-vault audit brief."""
    cons = Console(record=True, width=110, force_terminal=True, color_system="truecolor")
    cons.print()
    cons.rule("[bold]reports/mimo_vault_long.md[/bold] · excerpt")
    cons.print()
    cons.print(Text("# Risk Audit · WBTC/USDC · LONG", style="bold magenta"))
    cons.print(Text("Score: 42 / 100  ·  Band: caution", style="bold yellow"))
    cons.print()
    cons.print(Text("trade summary", style="dim"))
    cons.print(Text("  asset       WBTC/USDC"))
    cons.print(Text("  entry       95000"))
    cons.print(Text("  stop_loss   60000"))
    cons.print(Text("  collat      1.5×"))
    cons.print(Text("  venue       mimo-vault"))
    cons.print()
    cons.print(Panel(
        Text(
            "1. [HIGH] MIMO-010 — stop_loss is below Mimo vault liquidation price\n\n"
            "Why it matters. At collateral_ratio 1.5, a long entry at 95000\n"
            "liquidates near 63333.33. The declared stop_loss 60000 sits below\n"
            "that level — the vault gets liquidated and the stop never fires,\n"
            "losing the entire collateral.\n\n"
            "Suggested fix. Move stop_loss above 63333.33 (recommend 5-10%\n"
            "buffer over liquidation), or increase collateral_ratio.",
            style="white",
        ),
        title="finding 1 / 2",
        border_style="red",
        width=92,
    ))
    cons.print()
    cons.print(Text("→ Mimo Capital integration: continuous-audit on every signal publish.",
                    style="bold cyan"))
    cons.print()
    export(cons, "05_brief", "risk brief · mimo_vault_long")


def main() -> int:
    if not DB.exists():
        print(f"ERROR: tracker DB not found at {DB}.")
        print("Run `python scripts/generate_proof.py` first.")
        return 1

    IMG_DIR.mkdir(parents=True, exist_ok=True)
    for stale in IMG_DIR.glob("*.png"):
        stale.unlink()
    for stale in IMG_DIR.glob("*.svg"):
        stale.unlink()

    print(f"writing screenshots → {IMG_DIR}")
    print()
    with Tracker(DB) as tracker:
        shot_monitor(tracker)
        shot_tokens(tracker)
        shot_agents(tracker)
        shot_runs(tracker)
    shot_brief()
    print()
    print("done.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
