"""DeepSeek OpenAI-compatible LLM client with Token/Time ledger and 0-Token MockLLMClient."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable

from src.utils.config import AppConfig, load_config

try:
    from openai import OpenAI
except ImportError:  # pragma: no cover
    OpenAI = None


@dataclass
class LLMResponse:
    content: str
    prompt_tokens: int
    completion_tokens: int
    elapsed_s: float
    model: str
    ok: bool = True
    error: str = ""
    finish_reason: str = ""
    reasoning_chars: int = 0
    reasoning_effort: str = ""


class BaseLLMClient:
    def chat(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.2,
        max_tokens: int = 2500,
        model: str | None = None,
        reasoning_effort: str | None = None,
    ) -> LLMResponse:
        raise NotImplementedError


class DeepSeekClient(BaseLLMClient):
    """OpenAI-compatible DeepSeek client with retry/backoff and exact token accounting."""

    def __init__(self, config: AppConfig | None = None) -> None:
        self.config = config or load_config()
        if OpenAI is None:
            raise RuntimeError("openai package is not installed in current Python environment")
        if not self.config.deepseek_api_key:
            raise RuntimeError("DEEPSEEK_API_KEY is empty. Configure .env before calling real DeepSeek API.")
        self._client = OpenAI(
            api_key=self.config.deepseek_api_key,
            base_url=self.config.deepseek_base_url,
            timeout=self.config.deepseek_timeout_s,
        )

    def chat(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.2,
        max_tokens: int = 8192,
        model: str | None = None,
        reasoning_effort: str | None = None,
    ) -> LLMResponse:
        backoff = [2.0, 6.0]
        last_err = ""
        active_model = (model or self.config.deepseek_model).strip() or self.config.deepseek_model
        effort_raw = self.config.deepseek_reasoning_effort if reasoning_effort is None else reasoning_effort
        effort_val = (effort_raw or "").strip().lower()
        if effort_val == "disabled":
            effort_val = "none"
        use_effort = effort_val in {"none", "minimal", "low", "medium", "high"}
        for attempt in range(self.config.deepseek_max_retries + 1):
            t0 = time.monotonic()
            try:
                kwargs: dict[str, Any] = {
                    "model": active_model,
                    "messages": messages,
                    "max_tokens": max_tokens,
                }
                if use_effort:
                    kwargs["reasoning_effort"] = effort_val
                    if effort_val == "none":
                        kwargs["temperature"] = temperature
                else:
                    kwargs["temperature"] = temperature
                resp = self._client.chat.completions.create(**kwargs)
                elapsed = round(time.monotonic() - t0, 3)
                choice = resp.choices[0] if resp.choices else None
                msg = choice.message if choice else None
                content = (msg.content or "") if msg else ""
                reasoning = getattr(msg, "reasoning_content", "") or ""
                finish_reason = (getattr(choice, "finish_reason", "") or "") if choice else ""
                usage = getattr(resp, "usage", None)
                p_tok = int(getattr(usage, "prompt_tokens", 0) or 0)
                c_tok = int(getattr(usage, "completion_tokens", 0) or 0)
                if p_tok == 0:
                    p_tok = sum(len(m.get("content", "")) for m in messages) // 3
                if c_tok == 0:
                    c_tok = (len(content) + len(reasoning)) // 3
                return LLMResponse(
                    content=content,
                    prompt_tokens=p_tok,
                    completion_tokens=c_tok,
                    elapsed_s=elapsed,
                    model=active_model,
                    ok=True,
                    finish_reason=finish_reason,
                    reasoning_chars=len(reasoning),
                    reasoning_effort=effort_val if use_effort else "",
                )
            except Exception as exc:
                last_err = f"{type(exc).__name__}: {exc}"
                # If server rejects reasoning_effort param, retry immediately without it
                if use_effort and "reasoning_effort" in last_err.lower():
                    use_effort = False
                    continue
                if attempt < self.config.deepseek_max_retries:
                    time.sleep(backoff[min(attempt, len(backoff) - 1)])
        return LLMResponse(
            content="",
            prompt_tokens=0,
            completion_tokens=0,
            elapsed_s=0.0,
            model=active_model,
            ok=False,
            error=last_err,
            reasoning_effort=effort_val if use_effort else "",
        )


@dataclass
class MockLLMClient(BaseLLMClient):
    """Deterministic 0-Token LLM client for full-branch workflow & regression tests."""

    responses: list[str | LLMResponse | Callable[[list[dict[str, str]]], str | LLMResponse]] = field(
        default_factory=list
    )
    calls: list[list[dict[str, str]]] = field(default_factory=list)
    call_meta: list[dict[str, Any]] = field(default_factory=list)
    _idx: int = 0

    def chat(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.2,
        max_tokens: int = 2500,
        model: str | None = None,
        reasoning_effort: str | None = None,
    ) -> LLMResponse:
        self.calls.append(messages)
        self.call_meta.append(
            {
                "temperature": temperature,
                "max_tokens": max_tokens,
                "model": model,
                "reasoning_effort": reasoning_effort,
            }
        )
        if not self.responses:
            return LLMResponse(
                content="",
                prompt_tokens=0,
                completion_tokens=0,
                elapsed_s=0.01,
                model=model or "mock",
                ok=False,
                error="MockLLMClient has no scripted responses",
                reasoning_effort=reasoning_effort or "",
            )
        item = self.responses[min(self._idx, len(self.responses) - 1)]
        self._idx += 1
        if callable(item):
            item = item(messages)
        if isinstance(item, LLMResponse):
            return item
        p_tok = max(50, sum(len(m.get("content", "")) for m in messages) // 4)
        c_tok = max(20, len(item) // 4)
        return LLMResponse(
            content=item,
            prompt_tokens=p_tok,
            completion_tokens=c_tok,
            elapsed_s=0.01,
            model=model or "mock",
            ok=True,
            reasoning_effort=reasoning_effort or "",
        )
