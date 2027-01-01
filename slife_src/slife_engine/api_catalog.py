"""Suggested free / freemium LLM APIs for the publishing engine."""
from __future__ import annotations

# Each entry powers the API Setup dropdown and step-by-step guide.
API_PROVIDERS = [
    {
        "id": "groq",
        "name": "Groq",
        "backend": "groq",
        "free": True,
        "signup_url": "https://console.groq.com/keys",
        "docs_url": "https://console.groq.com/docs/quickstart",
        "key_prefix": "gsk_",
        "model_default": "qwen/qwen3.8-27b",
        "notes": "Fast free tier. Tight output-token-per-minute limit — the engine paces automatically.",
        "steps": [
            "Open the Groq Console (button below).",
            "Sign up or log in with Google / GitHub / email.",
            "Go to API Keys (left menu or the Keys page).",
            "Click Create API Key, name it e.g. SlifeStrife, create it.",
            "Click Copy on the key (starts with gsk_).",
            "Return here and press “Paste key from clipboard”.",
        ],
    },
    {
        "id": "openai",
        "name": "OpenAI",
        "backend": "openai",
        "free": False,
        "signup_url": "https://platform.openai.com/api-keys",
        "docs_url": "https://platform.openai.com/docs/quickstart",
        "key_prefix": "sk-",
        "model_default": "gpt-4o-mini",
        "notes": "Paid usage. Higher limits; good quality. Billing must be set up on the account.",
        "steps": [
            "Open the OpenAI API keys page (button below).",
            "Sign up or log in.",
            "Create a new secret key.",
            "Copy the key (shown once; starts with sk-).",
            "Return here and press “Paste key from clipboard”.",
        ],
    },
    {
        "id": "openrouter",
        "name": "OpenRouter",
        "backend": "openrouter",
        "free": True,
        "signup_url": "https://openrouter.ai/keys",
        "docs_url": "https://openrouter.ai/docs/quick-start",
        "key_prefix": "sk-or-",
        "model_default": "meta-llama/llama-3.1-8b-instruct:free",
        "notes": "Many models, including free ones. Good fallback when Groq is rate-limited.",
        "steps": [
            "Open OpenRouter Keys (button below).",
            "Sign up or log in.",
            "Create a key.",
            "Copy it (often starts with sk-or-).",
            "Return here and press “Paste key from clipboard”.",
        ],
    },
    {
        "id": "together",
        "name": "Together.ai",
        "backend": "together",
        "free": True,
        "signup_url": "https://api.together.xyz/settings/api-keys",
        "docs_url": "https://docs.together.ai/docs/quickstart",
        "key_prefix": "",
        "model_default": "meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo",
        "notes": "Free credit for new accounts; then paid. OpenAI-compatible API.",
        "steps": [
            "Open Together API Keys (button below).",
            "Sign up or log in.",
            "Create an API key and copy it.",
            "Return here and press “Paste key from clipboard”.",
        ],
    },
    {
        "id": "template",
        "name": "Template only (no API)",
        "backend": "template",
        "free": True,
        "signup_url": "",
        "docs_url": "",
        "key_prefix": "",
        "model_default": "",
        "notes": "Works offline with built-in chapter templates + humaniser. No key needed.",
        "steps": [
            "Select Template only.",
            "No account or key is required.",
            "Press Save — generation will use local templates.",
        ],
    },
]


def get_provider(provider_id: str) -> dict | None:
    for p in API_PROVIDERS:
        if p["id"] == provider_id:
            return p
    return None


def list_names() -> list[str]:
    return [p["name"] for p in API_PROVIDERS]


def by_name(name: str) -> dict | None:
    for p in API_PROVIDERS:
        if p["name"] == name:
            return p
    return None
