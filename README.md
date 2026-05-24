# AI Trading Signal Auditor

[![tests](https://img.shields.io/badge/tests-27%20passing-brightgreen)](#tests)
[![pipeline](https://img.shields.io/badge/pipeline-5%20agents-blue)](#pipeline)
[![bundle](https://img.shields.io/badge/proof--bundle-included-purple)](docs/Proof_bundle.zip)

Multi-agent risk auditor for trading signals. Pipeline:
**Parser → Rule Auditor → Market Context → LLM Reasoner → Report Synth.**
Surfaces missing stops, sub-1R reward:risk, over-leverage that liquidates
before the stop, expired signals, unverifiable sources, scam-channel claims,
and the Mimo-specific risk: a vault-borrow signal whose stop sits below the
liquidation price implied by its declared collateral ratio.

> **Mimo Capital integration.** Reference proof bundle for a continuous-audit
> layer over every Mimo signal publish. Drop-in: set `LLM_BASE_URL` to Mimo's
> endpoint and `LLM_MODEL` to the Mimo reviewer model. Alerts can be piped to
> Discord or Telegram for the protocol team. Headline rule (`MIMO-010`)
> verifies on every signal that `stop_loss > liquidation_price` for the
> declared `collateral_ratio` — exactly the bug-class that turns a "stopped
> out" trade into a "vault liquidated" full-collateral loss.

## Highlights

| Live audit on a Mimo-vault signal |
|:--:|
| ![monitor](docs/images/01_monitor.png) |

| Token usage breakdown | Per-agent timings |
|:--:|:--:|
| ![tokens](docs/images/02_tokens.png) | ![agents](docs/images/03_agents.png) |

| Recent runs across all 5 seeds | Per-finding risk brief render |
|:--:|:--:|
| ![runs](docs/images/04_runs.png) | ![brief](docs/images/05_brief.png) |

## Reproduce the bundle

```bash
# 1. set up
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"

# 2. run tests
python -m pytest -q                       # 27 passed

# 3. regenerate the proof artifacts
python scripts/generate_proof.py          # populates data/tracker.sqlite + reports/
python scripts/generate_screenshots.py    # writes 5 PNGs to docs/images/
python scripts/build_bundle.py            # writes docs/Proof_bundle.zip

# 4. inspect via CLI
signal-audit audit seeds/mimo_vault_long.json
signal-audit stats
signal-audit runs
```

The generators are idempotent — re-running wipes prior state and rebuilds.

## Provider swap (for Mimo or any OpenAI-compatible endpoint)

The reasoner uses an OpenAI-compatible client. Switching providers is two env
vars, no code change:

| Provider | `LLM_BASE_URL` | `LLM_MODEL` |
|---|---|---|
| **Mimo Capital** | `https://api.mimo.capital/v1` | `mimo-reviewer-1` |
| OpenAI | `https://api.openai.com/v1` | `gpt-4o-mini` |
| DeepSeek | `https://api.deepseek.com/v1` | `deepseek-chat` |
| Together | `https://api.together.xyz/v1` | `meta-llama/...` |
| OpenRouter | `https://openrouter.ai/api/v1` | `anthropic/claude-3.5-sonnet` |
| Local vLLM | `http://localhost:8000/v1` | (whatever you serve) |
| llama.cpp | `http://localhost:8080/v1` | (whatever you serve) |

> The reference proof bundle was generated with Claude (via a direct adapter
> that pre-records the reasoner's narration deterministically) so the run
> reproduces verbatim without a live API key. Swapping in a real endpoint is
> a two-line change.

## Pipeline

```
signal.json
    │
    ▼
┌──────────┐    ┌──────────────┐    ┌──────────────┐    ┌────────────┐    ┌──────────┐
│  Parser  │ ─▶ │ Rule Auditor │ ─▶ │ Market Ctx   │ ─▶ │  Reasoner  │ ─▶ │  Synth   │
└──────────┘    └──────────────┘    └──────────────┘    └────────────┘    └──────────┘
   schema           ruleset           venue/oracle           LLM           markdown +
                                                                            SQLite log
```

Every stage logs to `data/tracker.sqlite` (LLM calls + run records). The
tracker is the audit trail reviewers ask for: how many tokens, which agents,
how long, on which seed.

## Rule coverage

| ID | Severity weight | What it catches |
|---|---|---|
| `RISK-001` | high | No stop-loss declared |
| `RISK-002` | high | Stop / target on wrong side of entry |
| `RISK-003` | medium | Reward:risk ratio sub-1 |
| `LEV-004` | high | Leverage liquidates before stop_loss |
| `TIME-005` | medium | Signal expired |
| `SRC-006` | low | No sources declared |
| `SRC-007` | medium | All sources are unverifiable channels (TG/DC tips) |
| `CLAIM-008` | medium | Unprovable performance claim ('100% win', 'guaranteed') |
| `MIMO-009` | high | Mimo-vault signal missing collateral_ratio |
| `MIMO-010` | high | stop_loss below Mimo vault liquidation price |
| `RISK-011` | low | No take_profit declared |

## Project layout

```
ai-trading-signal-auditor/
├── src/signal_auditor/   # schema, rules, llm, pipeline, report, tracker, cli
├── tests/                # 27 pytest cases, all green
├── seeds/                # 5 signal JSONs (clean, scam, over-lev, mimo, expired)
├── scripts/              # generate_proof, generate_screenshots, build_bundle
├── reports/              # 5 generated audit briefs
├── data/tracker.sqlite   # populated by generate_proof
├── docs/images/          # 5 hero screenshots
└── docs/Proof_bundle.zip # zipped artifact bundle for submission
```

## License

MIT.
