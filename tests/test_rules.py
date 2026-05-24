from signal_auditor.rules import audit_signal
from signal_auditor.schema import load_signal, parse_signal


def _ids(findings):
    return {f.rule_id for f in findings}


def test_clean_signal_emits_no_high(seeds_dir):
    s = load_signal(seeds_dir / "clean_eth_long.json")
    findings = audit_signal(s)
    high = [f for f in findings if f.severity == "high"]
    assert high == []


def test_scam_signal_flags_unprovable_claim_and_weak_sources(seeds_dir):
    s = load_signal(seeds_dir / "scam_doge_long.json")
    ids = _ids(audit_signal(s))
    assert "RISK-001" in ids       # missing stop
    assert "CLAIM-008" in ids
    assert "SRC-007" in ids


def test_over_leveraged_flags_lev004(seeds_dir):
    s = load_signal(seeds_dir / "over_leveraged_sol.json")
    ids = _ids(audit_signal(s))
    assert "LEV-004" in ids


def test_mimo_vault_long_flags_liquidation(seeds_dir):
    s = load_signal(seeds_dir / "mimo_vault_long.json")
    ids = _ids(audit_signal(s))
    # entry 95000, ratio 1.5 → liq ~ 63333; stop 60000 < liq → MIMO-010
    assert "MIMO-010" in ids


def test_expired_inverted_flags_time_and_rr(seeds_dir):
    s = load_signal(seeds_dir / "expired_inverted_avax.json")
    ids = _ids(audit_signal(s))
    assert "TIME-005" in ids
    # short with TP > entry → wrong-side
    assert "RISK-002" in ids


def test_rule_rr_below_one_emits_medium():
    s = parse_signal({
        "id": "x", "asset": "ETH/USDC", "side": "long",
        "entry": 100, "stop_loss": 95, "take_profit": 103,
    })
    ids = _ids(audit_signal(s))
    assert "RISK-003" in ids


def test_rule_missing_target_only_low():
    s = parse_signal({
        "id": "x", "asset": "ETH/USDC", "side": "long",
        "entry": 100, "stop_loss": 95,
    })
    findings = audit_signal(s)
    ids = _ids(findings)
    assert "RISK-011" in ids


def test_rule_no_sources_low():
    s = parse_signal({
        "id": "x", "asset": "ETH/USDC", "side": "long",
        "entry": 100, "stop_loss": 95, "take_profit": 110,
    })
    ids = _ids(audit_signal(s))
    assert "SRC-006" in ids


def test_rule_mimo_missing_collateral_ratio():
    s = parse_signal({
        "id": "x", "asset": "WBTC/USDC", "side": "long",
        "entry": 90000, "stop_loss": 80000, "take_profit": 100000,
        "venue": "mimo-vault",
    })
    ids = _ids(audit_signal(s))
    assert "MIMO-009" in ids


def test_findings_sorted_by_severity(seeds_dir):
    s = load_signal(seeds_dir / "scam_doge_long.json")
    sev_idx = [{"high": 0, "medium": 1, "low": 2, "info": 3}[f.severity]
               for f in audit_signal(s)]
    assert sev_idx == sorted(sev_idx)
