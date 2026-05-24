"""Pre-baked LLM reasoner narrations for the proof bundle."""
from __future__ import annotations


RESPONSES: dict[tuple[str, str], str] = {
    ("reasoner", "clean_eth_long"): """\
**Verdict: act with standard sizing.** ETH/USDC long at 3850 with stop at 3720
and target at 4250 is internally consistent and well-documented. Reward:risk
≈ 3.08R, leverage 2× is conservative, and the source list cites both an
exchange feed and a Chainlink round — the trade is auditable end-to-end.

**Per-finding analysis.** No high or medium findings emitted. The static
auditor classifies this as the reference clean signal: stop on the loss side,
target on the gain side, leverage well below liquidation distance, sources
verifiable.

**Mimo integration note.** This is the *target shape* a Mimo signal channel
should publish. CI can use this as the diff baseline when evaluating new
signals from the same provider.

**Risk score: 0 / 100 — band: clean.**
""",

    ("reasoner", "scam_doge_long"): """\
**Verdict: reject.** The DOGE/USDT long at 0.182 is a textbook scam-channel
signal. Three structural problems compound: (1) no stop-loss declared, so
the trader has open-ended downside; (2) leverage 25× on a 1h scalp with no
stop puts liquidation roughly 3.5% from entry — DOGE 1h candles regularly
move further than that; (3) rationale text contains 'risk-free', '100%
guaranteed', 'no loss', and 'always wins' simultaneously, which is a
boundary-case scam tell, and (4) sources are exclusively Telegram + Discord
chat-rooms with no market-data or oracle reference.

**Per-finding analysis.**
- *RISK-001 (high).* No stop-loss. At 25× this means full account blow-up
  on the first adverse candle.
- *CLAIM-008 (medium).* Multiple unprovable claims in the rationale.
  Strong scam/affiliate-promo signal — downgrade the issuer in your
  trust registry.
- *SRC-007 (medium).* Every source is an unverifiable chat-room. No
  way to reproduce the analysis or attribute responsibility post-loss.

**Risk score: 60 / 100 — band: risky.** Refuse to forward this signal to
any execution layer.
""",

    ("reasoner", "over_leveraged_sol"): """\
**Verdict: reject — leverage liquidates before stop.** SOL/USDC long at
175 with stop at 168 (a 4.0% stop) and 50× leverage is structurally
unworkable. At 50×, the liquidation price sits around 1.5% from entry
(~172.4). The position auto-liquidates well before the 168 stop ever
fires, so the stop is decorative and the trader loses 100% of margin.

**Per-finding analysis.**
- *LEV-004 (high).* The 4.0% stop is wider than the 1.5%
  liquidation distance at 50× leverage. To make this trade viable, drop
  leverage to ≤ 22× (so liq sits beyond the stop), or tighten the stop to
  inside ~1.3% from entry.

**Mimo integration note.** Same logic applies if the trade were placed in
a Mimo vault with leveraged borrowing — the auditor would flag any stop
that sits inside the liquidation buffer.

**Risk score: 30 / 100 — band: caution.** Pass on the trade or have the
issuer republish with corrected leverage.
""",

    ("reasoner", "mimo_vault_long"): """\
**Verdict: reject — vault liquidates before stop.** WBTC/USDC long via
mimo-vault at 95000 with collateral_ratio 1.5 places the vault liquidation
price at roughly 63333 (entry / collateral_ratio). The declared stop_loss
at 60000 sits *below* that level — the vault will be auto-liquidated by
the protocol and the user loses their entire collateral before the stop
order ever has a chance to fire.

**Per-finding analysis.**
- *MIMO-010 (high).* stop_loss 60000 is below liquidation price ≈ 63333.
  Either (a) raise stop_loss to ≥ 66500 (a 5% buffer above liquidation),
  or (b) increase collateral_ratio above 1.6 (which moves liquidation
  to ~59375, below the existing stop).

**Mimo integration note.** This is the headline feature of the
auditor for Mimo Capital: a continuous check that every vault-leveraged
trade signal keeps its stop *above* the on-chain liquidation price
implied by the protocol's current LTV. Run on every Mimo signal-channel
publish, alert via Discord/Telegram on violation.

**Risk score: 30 / 100 — band: caution.** Block until republished with a
stop above liquidation.
""",

    ("reasoner", "expired_inverted_avax"): """\
**Verdict: reject — stale and structurally inverted.** AVAX/USDT short at
38.5 was issued for a window that already closed (expires_at 2024-02-01,
well in the past). The market context that produced the setup is no
longer valid. Worse, the take_profit at 42.0 sits *above* the entry on a
short, which inverts the trade: stop should be the loss side, target the
gain side.

**Per-finding analysis.**
- *RISK-002 (high).* Stop and target on wrong side of entry for a short.
  Either the side label is wrong (this is a long) or the stop/target
  values are swapped. Republish.
- *TIME-005 (medium).* Signal expired ~482 days ago. Discard regardless
  of the structural fix above.

**Risk score: 42 / 100 — band: caution.** Reject and wait for a fresh
publish.
""",
}
