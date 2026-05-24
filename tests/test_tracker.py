from signal_auditor.tracker import LLMCall, RunRecord, Tracker


def test_logs_llm_calls(tmp_path):
    with Tracker(tmp_path / "t.sqlite") as t:
        t.log_llm(LLMCall("reasoner", "m", 100, 50, 200, "x"))
        t.log_llm(LLMCall("parser", "m", 0, 0, 5, "x"))
        totals = t.totals()
    assert totals["calls"] == 2
    assert totals["total_tokens"] == 150


def test_per_agent(tmp_path):
    with Tracker(tmp_path / "t.sqlite") as t:
        t.log_llm(LLMCall("reasoner", "m", 100, 50, 200, "a"))
        t.log_llm(LLMCall("reasoner", "m", 200, 100, 300, "b"))
        t.log_llm(LLMCall("parser", "m", 0, 0, 5, "a"))
        agents = {a["agent"]: a for a in t.per_agent()}
    assert agents["reasoner"]["calls"] == 2
    assert agents["reasoner"]["tokens"] == 450


def test_runs(tmp_path):
    with Tracker(tmp_path / "t.sqlite") as t:
        t.log_run(RunRecord("v", "ETH/USDC", "long", 5, 2, 2, 1, 75, "risky", 1200, "/r/v.md"))
        rows = t.recent_runs()
    assert rows[0]["band"] == "risky"
    assert rows[0]["asset"] == "ETH/USDC"
