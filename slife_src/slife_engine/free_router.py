"""Opt-in free-model routing prototype. Does not alter the existing book engine.

Only explicitly allowlisted free endpoints are used. Credentials come from environment.
No automatic paid fallback, no credential logging, and no cross-provider key reuse.
"""
from __future__ import annotations

import os
import time
from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class Route:
    provider: str
    model: str
    env_key: str
    base_url: str


# Verified Groq free-plan model IDs; OpenRouter's free router is opt-in.
ROUTES = (
    Route("groq", "openai/gpt-oss-120b", "GROQ_API_KEY", "https://<scrubbed-url-domain>/openai/v1"),
    Route("groq", "qwen/qwen3.8-27b", "GROQ_API_KEY", "https://<scrubbed-url-domain>/openai/v1"),
    Route("groq", "openai/gpt-oss-20b", "GROQ_API_KEY", "https://<scrubbed-url-domain>/openai/v1"),
    Route("openrouter", "openrouter/free", "OPENROUTER_API_KEY", "https://<scrubbed-url-domain>/api/v1"),
)


class RoutesExhausted(RuntimeError):
    pass


def configured_routes(env=None):
    env = os.environ if env is None else env
    return [r for r in ROUTES if env.get(r.env_key)]


def generate(system: str, prompt: str, *, max_tokens: int = 1500,
             temperature: float = 0.6, routes=None,
             client_factory: Callable | None = None, on_event: Callable | None = None):
    """Return (text, provider, model). Fail over only on 429/5xx/connection errors.

    The same prompt is retried only when no usable text was returned. No hidden
    background charges: routes must be explicitly allowlisted by this module.
    """
    if not 1 <= max_tokens <= 8192:
        raise ValueError("max_tokens must be between 1 and 8192")
    routes = list(configured_routes() if routes is None else routes)
    if not routes:
        raise RoutesExhausted("No free routes configured. Set GROQ_API_KEY or OPENROUTER_API_KEY locally.")
    if client_factory is None:
        from openai import OpenAI
        client_factory = OpenAI
    last_errors = []
    for route in routes:
        key = os.environ.get(route.env_key, "")
        if not key:
            continue
        if on_event:
            on_event({"event": "attempt", "provider": route.provider, "model": route.model})
        try:
            client = client_factory(api_key=key, base_url=route.base_url)
            response = client.chat.completions.create(
                model=route.model, messages=[{"role": "system", "content": system},
                                             {"role": "user", "content": prompt}],
                max_tokens=max_tokens, temperature=temperature, timeout=90,
            )
            text = (response.choices[0].message.content or "").strip()
            if not text:
                raise RoutesExhausted("Model returned no usable text")
            if on_event:
                on_event({"event": "success", "provider": route.provider, "model": route.model})
            return text, route.provider, route.model
        except Exception as exc:
            # Never print exception text: some SDK errors may include sensitive details.
            status = getattr(exc, "status_code", None)
            retryable = status in (408, 429, 500, 502, 503, 504) or isinstance(exc, (TimeoutError, ConnectionError, RoutesExhausted))
            last_errors.append(f"{route.provider}/{route.model}: {type(exc).__name__}")
            if on_event:
                on_event({"event": "fallback" if retryable else "stopped", "provider": route.provider,
                          "model": route.model, "error_type": type(exc).__name__})
            if not retryable:
                raise RoutesExhausted("Stopped on non-retryable error: " + last_errors[-1]) from None
            time.sleep(0.2)
    raise RoutesExhausted("Free routes exhausted: " + "; ".join(last_errors))
