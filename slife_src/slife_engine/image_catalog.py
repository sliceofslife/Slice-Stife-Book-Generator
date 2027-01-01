"""Suggested free / low-cost image APIs for covers and illustrations.

Keys stay local. Signup happens on the provider site.
"""
from __future__ import annotations

IMAGE_PROVIDERS = [
    {
        "id": "pollinations",
        "name": "Pollinations (free, no key)",
        "free_tier": "Public image endpoint — no signup required for basic use",
        "signup_url": "https://pollinations.ai/",
        "docs_url": "https://github.com/pollinations/pollinations",
        "key_field": None,  # no key
        "backend": "pollinations",
        "good_for": "Fast cover drafts and chapter art with zero setup",
        "steps": [
            "No account required for basic image URLs.",
            "Optional: visit pollinations.ai to explore models and rate limits.",
            "In Slife Strife, choose Pollinations as the image backend — no key paste needed.",
            "If requests fail, wait a minute and retry, or add a key-based backend as fallback.",
        ],
    },
    {
        "id": "together",
        "name": "Together.ai (image models)",
        "free_tier": "Credit-based; often includes free starter credits",
        "signup_url": "https://api.together.xyz/",
        "docs_url": "https://docs.together.ai/docs/images-overview",
        "key_field": "together_api_key",
        "backend": "together",
        "good_for": "Higher-quality covers when you have Together credits",
        "steps": [
            "Open api.together.xyz and create a free account.",
            "Go to API Keys and create a key.",
            "Copy the key (starts with a long token).",
            "Paste it below and Save. Choose Together as image backend.",
        ],
    },
    {
        "id": "openai_images",
        "name": "OpenAI Images (DALL·E / gpt-image)",
        "free_tier": "Paid; free trial credits if available on new accounts",
        "signup_url": "https://platform.openai.com/api-keys",
        "docs_url": "https://platform.openai.com/docs/guides/images",
        "key_field": "openai_api_key",
        "backend": "openai_images",
        "good_for": "Strong commercial covers when you have OpenAI credit",
        "steps": [
            "Create an OpenAI platform account.",
            "Add billing or use any free trial credit if offered.",
            "Create an API key under API keys.",
            "Paste the key and set backend to OpenAI Images.",
        ],
    },
    {
        "id": "local",
        "name": "Local procedural (always free)",
        "free_tier": "Unlimited — generated on your machine with PIL/SVG",
        "signup_url": "",
        "docs_url": "",
        "key_field": None,
        "backend": "local",
        "good_for": "Offline placeholder covers and consistent series color systems",
        "steps": [
            "No signup. Select Local procedural as the image backend.",
            "Covers use genre palettes and typography — good for testing the pipeline.",
            "Replace with Pollinations or Together when you want photographic / painted art.",
        ],
    },
]


def by_id(pid: str) -> dict | None:
    for p in IMAGE_PROVIDERS:
        if p["id"] == pid or p["backend"] == pid:
            return p
    return None


def names() -> list[str]:
    return [p["name"] for p in IMAGE_PROVIDERS]
