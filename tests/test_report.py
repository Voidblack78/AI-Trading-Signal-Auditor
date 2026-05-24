from signal_auditor.rules import Finding
from signal_auditor.schema import parse_signal
from signal_auditor.report import score_findings, build_report, render_markdown


def _f(sev, rid="X"):
    return Finding(rule_id=rid, title="t", severity=sev,
                   rationale="r", fix_hint="h")


def test_score_clean_when_empty():
    score, band, _ = score_findings([])
    assert score == 0 and band == "clean"


def test_score_reject_band():
    score, band, _ = score_findings([_f("high")] * 3)
    assert band == "reject"


def test_score_caps_at_100():
    score, _, _ = score_findings([_f("high")] * 10)
    assert score == 100


def test_render_markdown_includes_signal_table():
    s = parse_signal({"id": "X", "asset": "ETH/USDC", "side": "long",
                      "entry": 100, "stop_loss": 90, "take_profit": 130,
                      "leverage": 5})
    report = build_report("eth", s, [_f("high", "RISK-001")], "narration text")
    md = render_markdown(report)
    assert "ETH/USDC" in md
    assert "narration text" in md
    assert "RISK-001" in md
    assert "**Score:**" in md
