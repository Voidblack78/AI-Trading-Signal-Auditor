"""Risk rule engine — surface-level audit checks for trading signals.

Rules cover the bug-classes that show up in real signal channels: missing
stop-loss, RR ratio that doesn't make sense, over-leveraged entries that
liquidate before TP, stale/expired signals, sources that are just 'TG group',
unprovable claims ('100% win rate'), and the Mimo-specific risk: a vault-
borrow signal whose stop_loss sits below the liquidation price for the
declared collateral_ratio.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Literal

from .schema import Signal


Severity = Literal["high", "medium", "low", "info"]


@dataclass
class Finding:
    rule_id: str
    title: str
    severity: Severity
    rationale: str
    fix_hint: str

    def to_dict(self) -> dict:
        return {
            "rule_id": self.rule_id,
            "title": self.title,
            "severity": self.severity,
            "rationale": self.rationale,
            "fix_hint": self.fix_hint,
        }


# --- individual rules ----------------------------------------------------

def _check_missing_stop(s: Signal) -> list[Finding]:
    if s.has_stop:
        return []
    return [Finding(
        rule_id="RISK-001",
        title="No stop-loss declared",
        severity="high",
        rationale=(
            "Signal has no stop_loss field. Without a pre-committed exit, the "
            "trader is exposed to open-ended drawdown — the most common cause "
            "of full account blow-ups in retail signal-following."
        ),
        fix_hint=(
            "Require every signal to declare an explicit stop_loss. For trend "
            "trades, place it beyond the most recent swing high/low; for mean-"
            "reversion, beyond the volatility band entry was taken from."
        ),
    )]


def _check_rr_ratio(s: Signal) -> list[Finding]:
    if not (s.has_stop and s.has_target):
        return []
    if s.is_long:
        risk = s.entry - s.stop_loss
        reward = s.take_profit - s.entry
    else:
        risk = s.stop_loss - s.entry
        reward = s.entry - s.take_profit
    if risk <= 0 or reward <= 0:
        return [Finding(
            rule_id="RISK-002",
            title="Stop / target on wrong side of entry",
            severity="high",
            rationale=(
                f"For a {s.side} on {s.asset}, the stop_loss and take_profit "
                "are not consistent with the trade direction (stop should be "
                "the loss side, target the gain side)."
            ),
            fix_hint=(
                "For longs, stop_loss < entry < take_profit. For shorts, "
                "stop_loss > entry > take_profit. Re-check the signal."
            ),
        )]
    rr = reward / risk
    if rr < 1.0:
        return [Finding(
            rule_id="RISK-003",
            title=f"Reward:risk ratio sub-1 ({rr:.2f}R)",
            severity="medium",
            rationale=(
                f"Reward:risk = {rr:.2f}. The trade needs a >50% hit rate just "
                "to break even before fees and slippage. Most discretionary "
                "setups don't sustain that."
            ),
            fix_hint=(
                "Either move take_profit further out, tighten stop_loss to a "
                "tighter invalidation level, or pass on the trade."
            ),
        )]
    return []


def _check_over_leverage(s: Signal) -> list[Finding]:
    if s.leverage <= 3:
        return []
    if s.has_stop:
        if s.is_long:
            stop_pct = (s.entry - s.stop_loss) / s.entry
        else:
            stop_pct = (s.stop_loss - s.entry) / s.entry
    else:
        stop_pct = 0.05  # assume 5% if not declared (worst-case)
    # rough liquidation = 1 / leverage adjusted for maintenance margin (~0.5%)
    liq_pct = 1.0 / s.leverage - 0.005
    if stop_pct >= liq_pct:
        return [Finding(
            rule_id="LEV-004",
            title=f"Leverage {s.leverage}× liquidates before stop_loss triggers",
            severity="high",
            rationale=(
                f"At {s.leverage}× leverage, position liquidates around "
                f"{liq_pct * 100:.2f}% adverse move. The declared stop_loss is "
                f"{stop_pct * 100:.2f}% away — liquidation hits first, the stop "
                "never executes, and the trader loses 100% of margin."
            ),
            fix_hint=(
                f"Either reduce leverage so liq_pct > stop_pct (recommend "
                f"≤ {max(1, int(0.9 / max(stop_pct, 0.001)))}×), or tighten "
                "the stop closer to entry."
            ),
        )]
    return []


def _check_expired(s: Signal) -> list[Finding]:
    if not s.expires_at:
        return []
    try:
        exp = datetime.fromisoformat(s.expires_at.replace("Z", "+00:00"))
    except ValueError:
        return []
    now = datetime.now(timezone.utc)
    if exp < now:
        delta = now - exp
        return [Finding(
            rule_id="TIME-005",
            title=f"Signal expired {delta.days}d ago",
            severity="medium",
            rationale=(
                f"expires_at = {s.expires_at}, but current time is past it. "
                "Acting on a stale signal means the market context that "
                "produced the setup is no longer valid."
            ),
            fix_hint="Discard. Wait for the issuer to publish a fresh signal.",
        )]
    return []


def _check_sources_quality(s: Signal) -> list[Finding]:
    if not s.sources:
        return [Finding(
            rule_id="SRC-006",
            title="No sources declared",
            severity="low",
            rationale=(
                "Signal has no sources field. An auditable trade idea cites at "
                "least the data series it draws on (price action, on-chain "
                "metric, oracle feed)."
            ),
            fix_hint="Add a 'sources' list with at least one verifiable reference.",
        )]
    weak = [s for s in s.sources if re.search(
        r"^(tg|telegram|discord|whisper|insider|tip)", s, re.IGNORECASE
    )]
    if weak and len(weak) == len(s.sources):
        return [Finding(
            rule_id="SRC-007",
            title="All sources are unverifiable channels",
            severity="medium",
            rationale=(
                "Every declared source is an unverifiable chat-channel tip "
                f"({weak}). No price-data, on-chain, or oracle reference. "
                "Trade is unaccountable."
            ),
            fix_hint=(
                "Require at least one verifiable on-chain or market-data "
                "reference (TWAP window, liquidity-pool ID, oracle round)."
            ),
        )]
    return []


_CLAIM_PAT = re.compile(
    r"\b(100\s*%|guaranteed|risk-?free|no\s+loss|always\s+wins?|"
    r"\d{2,}\s*x\s+(in\s+)?(a\s+)?(day|week|hour))\b",
    re.IGNORECASE,
)


def _check_unprovable_claim(s: Signal) -> list[Finding]:
    if not s.rationale:
        return []
    m = _CLAIM_PAT.search(s.rationale)
    if not m:
        return []
    return [Finding(
        rule_id="CLAIM-008",
        title=f"Unprovable performance claim: '{m.group(0)}'",
        severity="medium",
        rationale=(
            "Rationale text contains a claim that no honest signal provider "
            "can substantiate. This is a strong scam/affiliate-promo tell."
        ),
        fix_hint=(
            "Reject the signal outright. If the issuer is a known channel, "
            "downgrade their trust score in your provider registry."
        ),
    )]


def _check_mimo_vault_liquidation(s: Signal) -> list[Finding]:
    """Mimo-specific: a vault-borrow signal must keep the stop above the
    liquidation price implied by its declared collateral_ratio.
    """
    if (s.venue or "").lower() != "mimo-vault":
        return []
    if s.collateral_ratio is None:
        return [Finding(
            rule_id="MIMO-009",
            title="Mimo-vault signal missing collateral_ratio",
            severity="high",
            rationale=(
                "Signal declares venue=mimo-vault but no collateral_ratio. "
                "Without it, downstream cannot compute the liquidation price "
                "and the position can be auto-liquidated before any stop "
                "triggers."
            ),
            fix_hint=(
                "Add collateral_ratio (e.g. 1.50 for 150% LTV) so the auditor "
                "can verify stop_loss > liquidation_price."
            ),
        )]
    # liquidation price for a long: entry / collateral_ratio
    if s.is_long:
        liq_price = s.entry / s.collateral_ratio
        if s.has_stop and s.stop_loss <= liq_price:
            return [Finding(
                rule_id="MIMO-010",
                title="stop_loss is below Mimo vault liquidation price",
                severity="high",
                rationale=(
                    f"At collateral_ratio {s.collateral_ratio}, a long entry "
                    f"at {s.entry} liquidates near {liq_price:.4f}. The "
                    f"declared stop_loss {s.stop_loss} sits at-or-below that "
                    "level — the vault gets liquidated and the stop never "
                    "fires, losing the entire collateral."
                ),
                fix_hint=(
                    f"Move stop_loss above {liq_price:.4f} (recommend a 5-10% "
                    "buffer over liquidation), or increase collateral_ratio."
                ),
            )]
    return []


def _check_no_target(s: Signal) -> list[Finding]:
    if s.has_target:
        return []
    return [Finding(
        rule_id="RISK-011",
        title="No take_profit declared",
        severity="low",
        rationale=(
            "Signal has no take_profit. Without a pre-committed exit, "
            "trade management drifts into hope-and-hold territory, and "
            "winners often round-trip back through entry."
        ),
        fix_hint="Define an explicit take_profit, even if it's a partial-take ladder.",
    )]


# --- public entrypoint ---------------------------------------------------

ALL_RULES = [
    _check_missing_stop,
    _check_rr_ratio,
    _check_over_leverage,
    _check_expired,
    _check_sources_quality,
    _check_unprovable_claim,
    _check_mimo_vault_liquidation,
    _check_no_target,
]


def audit_signal(s: Signal) -> list[Finding]:
    findings: list[Finding] = []
    for rule in ALL_RULES:
        findings.extend(rule(s))
    findings.sort(key=lambda f: (
        {"high": 0, "medium": 1, "low": 2, "info": 3}[f.severity], f.rule_id
    ))
    return findings
