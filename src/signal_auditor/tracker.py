"""SQLite-backed audit + token tracker."""
from __future__ import annotations

import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any


SCHEMA = """
CREATE TABLE IF NOT EXISTS llm_calls (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts INTEGER NOT NULL,
    agent TEXT NOT NULL,
    model TEXT NOT NULL,
    prompt_tokens INTEGER NOT NULL,
    completion_tokens INTEGER NOT NULL,
    total_tokens INTEGER NOT NULL,
    duration_ms INTEGER NOT NULL,
    seed TEXT NOT NULL,
    note TEXT
);

CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts INTEGER NOT NULL,
    seed TEXT NOT NULL,
    asset TEXT,
    side TEXT,
    findings_count INTEGER NOT NULL,
    severity_high INTEGER NOT NULL DEFAULT 0,
    severity_medium INTEGER NOT NULL DEFAULT 0,
    severity_low INTEGER NOT NULL DEFAULT 0,
    score INTEGER NOT NULL,
    band TEXT NOT NULL,
    duration_ms INTEGER NOT NULL,
    report_path TEXT
);

CREATE INDEX IF NOT EXISTS idx_llm_calls_seed ON llm_calls(seed);
CREATE INDEX IF NOT EXISTS idx_runs_seed ON runs(seed);
"""


@dataclass
class LLMCall:
    agent: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    duration_ms: int
    seed: str
    note: str = ""

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens


@dataclass
class RunRecord:
    seed: str
    asset: str | None
    side: str | None
    findings_count: int
    severity_high: int
    severity_medium: int
    severity_low: int
    score: int
    band: str
    duration_ms: int
    report_path: str | None = None


class Tracker:
    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def log_llm(self, call: LLMCall) -> int:
        cur = self.conn.execute(
            """INSERT INTO llm_calls
               (ts, agent, model, prompt_tokens, completion_tokens, total_tokens,
                duration_ms, seed, note)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (int(time.time()), call.agent, call.model, call.prompt_tokens,
             call.completion_tokens, call.total_tokens, call.duration_ms,
             call.seed, call.note),
        )
        self.conn.commit()
        return cur.lastrowid or 0

    def log_run(self, run: RunRecord) -> int:
        cur = self.conn.execute(
            """INSERT INTO runs
               (ts, seed, asset, side, findings_count, severity_high,
                severity_medium, severity_low, score, band, duration_ms, report_path)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (int(time.time()), run.seed, run.asset, run.side,
             run.findings_count, run.severity_high, run.severity_medium,
             run.severity_low, run.score, run.band, run.duration_ms,
             run.report_path),
        )
        self.conn.commit()
        return cur.lastrowid or 0

    def totals(self) -> dict[str, Any]:
        row = self.conn.execute(
            """SELECT COUNT(*) AS calls,
                      COALESCE(SUM(prompt_tokens), 0) AS prompt,
                      COALESCE(SUM(completion_tokens), 0) AS completion,
                      COALESCE(SUM(total_tokens), 0) AS total,
                      COALESCE(SUM(duration_ms), 0) AS duration_ms
               FROM llm_calls"""
        ).fetchone()
        runs = self.conn.execute("SELECT COUNT(*) AS n FROM runs").fetchone()
        return {
            "calls": row["calls"],
            "prompt_tokens": row["prompt"],
            "completion_tokens": row["completion"],
            "total_tokens": row["total"],
            "duration_ms": row["duration_ms"],
            "runs": runs["n"],
        }

    def per_agent(self) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            """SELECT agent, COUNT(*) AS calls,
                      SUM(total_tokens) AS tokens, AVG(duration_ms) AS avg_ms
               FROM llm_calls GROUP BY agent ORDER BY tokens DESC"""
        ).fetchall()
        return [dict(r) for r in rows]

    def recent_runs(self, limit: int = 20) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT * FROM runs ORDER BY ts DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]

    def close(self) -> None:
        self.conn.close()

    def __enter__(self) -> "Tracker":
        return self

    def __exit__(self, *_exc) -> None:
        self.close()
