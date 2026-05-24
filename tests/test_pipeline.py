from signal_auditor.llm import StubClient
from signal_auditor.pipeline import review
from signal_auditor.tracker import Tracker


def test_pipeline_end_to_end_clean(tmp_path, seeds_dir):
    with Tracker(tmp_path / "t.sqlite") as t:
        report, path = review(
            seeds_dir / "clean_eth_long.json",
            "clean", StubClient(), t, tmp_path / "reports",
        )
    assert path.exists()
    assert report.band in {"clean", "minor"}


def test_pipeline_end_to_end_mimo_vault(tmp_path, seeds_dir):
    with Tracker(tmp_path / "t.sqlite") as t:
        report, _ = review(
            seeds_dir / "mimo_vault_long.json",
            "vault", StubClient(), t, tmp_path / "reports",
        )
    assert any(f.rule_id == "MIMO-010" for f in report.findings)


def test_pipeline_logs_all_agents(tmp_path, seeds_dir):
    db = tmp_path / "t.sqlite"
    with Tracker(db) as t:
        review(seeds_dir / "scam_doge_long.json", "scam", StubClient(),
               t, tmp_path / "reports")
        agents = {a["agent"] for a in t.per_agent()}
    assert {"parser", "rule_auditor", "market_ctx", "reasoner", "synth"} <= agents


def test_pipeline_reject_band_for_scam(tmp_path, seeds_dir):
    with Tracker(tmp_path / "t.sqlite") as t:
        report, _ = review(
            seeds_dir / "scam_doge_long.json",
            "scam", StubClient(), t, tmp_path / "reports",
        )
    assert report.band in {"risky", "reject"}
