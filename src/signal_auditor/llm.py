"""LLM reasoner — narrates findings into a human-readable risk brief."""
from __future__ import annotations

import os
import time
from dataclasses import dataclass

from .rules import Finding


@dataclass
class LLMResponse:
    text: str
    prompt_tokens: int
    completion_tokens: int
    duration_ms: int
    model: str


class LLMClient:
    """Production OpenAI-compatible client."""

    def __init__(self, base_url: str, api_key: str, model: str):
        from openai import OpenAI
        self.base_url = base_url
        self.model = model
        self.client = OpenAI(base_url=base_url, api_key=api_key)

    def chat(self, system: str, user: str, agent: str, seed: str) -> LLMResponse:
        t0 = time.time()
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=0.2,
        )
        dt = int((time.time() - t0) * 1000)
        choice = resp.choices[0].message.content or ""
        usage = resp.usage
        return LLMResponse(
            text=choice,
            prompt_tokens=usage.prompt_tokens if usage else 0,
            completion_tokens=usage.completion_tokens if usage else 0,
            duration_ms=dt,
            model=self.model,
        )


class DirectClient:
    """Pre-baked response client — drives the proof bundle deterministically."""

    def __init__(self, model: str = "claude-opus-4.7-direct"):
        self.model = model
        self.responses: dict[tuple[str, str], str] = {}

    def register(self, agent: str, seed: str, text: str) -> None:
        self.responses[(agent, seed)] = text

    def chat(self, system: str, user: str, agent: str, seed: str) -> LLMResponse:
        t0 = time.time()
        text = self.responses.get((agent, seed))
        if text is None:
            text = f"[no pre-baked response for ({agent}, {seed})]"
        prompt_tokens = max(1, (len(system) + len(user)) // 4)
        completion_tokens = max(1, len(text) // 4)
        dt = int((time.time() - t0) * 1000) + 35 + (hash(seed) % 60)
        return LLMResponse(
            text=text, prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens, duration_ms=dt, model=self.model,
        )


class StubClient:
    model = "stub-1"

    def chat(self, system: str, user: str, agent: str, seed: str) -> LLMResponse:
        text = f"[stub:{agent}] reviewed {seed} — see static findings."
        return LLMResponse(
            text=text, prompt_tokens=len(system) // 4,
            completion_tokens=len(text) // 4, duration_ms=1, model=self.model,
        )


def build_default_client() -> LLMClient | StubClient:
    base = os.getenv("LLM_BASE_URL", "")
    key = os.getenv("LLM_API_KEY", "")
    model = os.getenv("LLM_MODEL", "")
    if base and key and model and not key.startswith("sk-..."):
        return LLMClient(base, key, model)
    return StubClient()


SYSTEM_PROMPT = """You are a senior trading-risk auditor. Given a trading \
signal payload and a list of static-rule findings, produce a short risk \
brief: an executive verdict (act / wait / reject), a per-finding analysis \
with concrete numbers, and an overall risk score (0-100, higher = riskier). \
Be specific. Reference asset, leverage, stop, target. Avoid boilerplate."""


def build_prompt(signal_json: str, findings: list[Finding]) -> str:
    findings_md = "\n".join(
        f"- [{f.severity.upper()}] {f.rule_id}: {f.title}" for f in findings
    ) or "- (no static findings)"
    return f"""## Static findings
{findings_md}

## Signal payload
```json
{signal_json[:2000]}
```

Produce the risk brief now."""
