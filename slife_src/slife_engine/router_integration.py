"""Opt-in adapter that connects the free router to the existing LLM call interface.

This is activated only by launch_free_router.py. The normal app.py is unchanged.
"""
from __future__ import annotations

import os
from .config import load_settings
from . import llm
from . import free_router


def install():
    """Install an in-process adapter before app modules import llm.call.

    Reads existing locally stored keys only in memory. No credentials are logged.
    Paid provider fallbacks are never attempted by this adapter.
    """
    settings = load_settings()
    for name, setting_names in {
        "GROQ_API_KEY": ("groq_api_key",),
        "OPENROUTER_API_KEY": ("openrouter_api_key", "llm_api_key"),
    }.items():
        if not os.environ.get(name):
            for setting in setting_names:
                value = settings.get(setting, "") or ""
                if name == "OPENROUTER_API_KEY" and not value.startswith("sk-or-"):
                    continue
                if value:
                    os.environ[name] = value
                    break

    def routed_call(system: str, user: str, max_tokens: int = 2200,
                    temperature: float = 0.85):
        text, provider, model = free_router.generate(
            system, user, max_tokens=min(max(1, int(max_tokens)), 8192),
            temperature=temperature,
        )
        # Existing callers expect (text, estimated_cost).
        return text, 0.0

    llm.call = routed_call
    return free_router.configured_routes()
