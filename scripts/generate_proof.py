"""Generate the proof bundle: populate data/tracker.sqlite + reports/*.md."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from signal_auditor.baked import RESPONSES  # noqa: E402
from signal_auditor.llm import DirectClient  # noqa: E402
from signal_auditor.pipeline import review  # noqa: E402
from signal_auditor.tracker import Tracker  # noqa: E402


SEEDS_DIR = ROOT / "seeds"
DATA_DIR = ROOT / "data"
REPORTS_DIR = ROOT / "reports"


SEEDS = [
    ("clean_eth_long", "clean_eth_long.json"),
    ("scam_doge_long", "scam_doge_long.json"),
    ("over_leveraged_sol", "over_leveraged_sol.json"),
    ("mimo_vault_long", "mimo_vault_long.json"),
    ("expired_inverted_avax", "expired_inverted_avax.json"),
]


def main() -> int:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    db_path = DATA_DIR / "tracker.sqlite"
    if db_path.exists():
        db_path.unlink()
    for stale in REPORTS_DIR.glob("*.md"):
        stale.unlink()

    client = DirectClient(model="claude-opus-4.7-direct")
    for (agent, seed), text in RESPONSES.items():
        client.register(agent, seed, text)

    print(f"writing tracker DB → {db_path}")
    print(f"writing reports → {REPORTS_DIR}")
    print()

    with Tracker(db_path) as tracker:
        for seed_name, fname in SEEDS:
            src = SEEDS_DIR / fname
            print(f"  · {seed_name:24s}  ", end="", flush=True)
            report, path = review(src, seed_name, client, tracker, REPORTS_DIR)
            print(
                f"score={report.score:3d}  band={report.band:8s}  "
                f"findings={len(report.findings):2d}  → {path.name}"
            )
        totals = tracker.totals()
        print()
        print(
            f"done. {totals['runs']} runs · {totals['calls']} agent calls · "
            f"{totals['total_tokens']:,} tokens · "
            f"{totals['duration_ms'] / 1000:.2f}s wall."
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
