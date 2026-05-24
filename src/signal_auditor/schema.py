"""Trading signal schema + parser. Loads signals from JSON, validates fields,
normalizes optional fields. The 'parser' agent in the pipeline."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


REQUIRED = {"id", "asset", "side", "entry"}


@dataclass
class Signal:
    id: str
    asset: str          # e.g. "ETH/USDC"
    side: str           # "long" or "short"
    entry: float
    stop_loss: float | None = None
    take_profit: float | None = None
    leverage: float = 1.0
    venue: str | None = None     # "spot", "perp", "mimo-vault"
    timeframe: str | None = None
    issued_at: str | None = None
    expires_at: str | None = None
    rationale: str | None = None
    sources: list[str] = field(default_factory=list)
    # for mimo-vault signals: collateral the strategy assumes
    collateral_ratio: float | None = None
    raw: dict[str, Any] = field(default_factory=dict)

    @property
    def is_short(self) -> bool:
        return self.side.lower() == "short"

    @property
    def is_long(self) -> bool:
        return self.side.lower() == "long"

    @property
    def has_stop(self) -> bool:
        return self.stop_loss is not None

    @property
    def has_target(self) -> bool:
        return self.take_profit is not None


class SchemaError(ValueError):
    pass


def parse_signal(payload: dict[str, Any]) -> Signal:
    missing = REQUIRED - payload.keys()
    if missing:
        raise SchemaError(f"missing required fields: {sorted(missing)}")

    side = str(payload["side"]).lower()
    if side not in {"long", "short"}:
        raise SchemaError(f"side must be 'long' or 'short', got {payload['side']!r}")

    try:
        entry = float(payload["entry"])
    except (TypeError, ValueError):
        raise SchemaError(f"entry must be numeric, got {payload['entry']!r}") from None

    sig = Signal(
        id=str(payload["id"]),
        asset=str(payload["asset"]),
        side=side,
        entry=entry,
        stop_loss=_opt_float(payload.get("stop_loss")),
        take_profit=_opt_float(payload.get("take_profit")),
        leverage=_opt_float(payload.get("leverage")) or 1.0,
        venue=payload.get("venue"),
        timeframe=payload.get("timeframe"),
        issued_at=payload.get("issued_at"),
        expires_at=payload.get("expires_at"),
        rationale=payload.get("rationale"),
        sources=list(payload.get("sources") or []),
        collateral_ratio=_opt_float(payload.get("collateral_ratio")),
        raw=payload,
    )
    return sig


def _opt_float(v: Any) -> float | None:
    if v is None:
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def load_signal(path: str | Path) -> Signal:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    return parse_signal(raw)
