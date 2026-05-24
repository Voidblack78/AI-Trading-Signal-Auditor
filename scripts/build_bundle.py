"""Build docs/Proof_bundle.zip. Pure Python."""
from __future__ import annotations

import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUNDLE = ROOT / "docs" / "Proof_bundle.zip"

INCLUDE = [
    "data/tracker.sqlite",
    "docs/application_description.txt",
]
INCLUDE_DIRS = ["reports", "docs/images", "seeds"]


def main() -> int:
    if BUNDLE.exists():
        BUNDLE.unlink()
    BUNDLE.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(BUNDLE, "w", zipfile.ZIP_DEFLATED) as zf:
        for rel in INCLUDE:
            p = ROOT / rel
            if p.is_file():
                zf.write(p, rel)
                print(f"  · {rel}")
        for d in INCLUDE_DIRS:
            base = ROOT / d
            for p in sorted(base.rglob("*")):
                if not p.is_file() or p.suffix == ".svg":
                    continue
                rel = p.relative_to(ROOT)
                zf.write(p, str(rel))
                print(f"  · {rel}")
    size_kb = BUNDLE.stat().st_size / 1024
    print()
    print(f"wrote {BUNDLE.relative_to(ROOT)} ({size_kb:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
