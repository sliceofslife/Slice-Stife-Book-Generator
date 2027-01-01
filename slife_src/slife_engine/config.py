import json, os
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"; DATA.mkdir(exist_ok=True)
OUT = BASE / "output"; OUT.mkdir(exist_ok=True)
CACHE = DATA / "cache"; CACHE.mkdir(exist_ok=True)
BIBLE_FILE = DATA / "book_bible.json"
SETTINGS_FILE = DATA / "settings.json"

DEFAULTS = {
    "words_per_book_min": 8000,
    "words_per_book_max": 25000,
    "chapters_per_book": 12,
    "illustrations_per_book": 8,
    "image_backend": "pollinations",
    "image_api_key": "",
    "image_fallbacks": ["local"],
    "together_api_key": "",
    "openai_api_key": "",
    "illustration_scope": 0,
    "illustration_style": 1,
    "image_model": "gpt-image-1",
    # llm_backend: template | groq | openai
    "llm_backend": "groq",
    "llm_api_key": "",
    "llm_primary": "openrouter",
    "llm_fallbacks": ["groq"],
    "llm_model": "qwen/qwen3.8-27b",
    "groq_api_key": "",
    "llm_budget_usd": 50.0,
    "max_model_calls": 400,
    "max_image_calls": 30,
    # Multi-pass chapter expansion (write → expand → polish). Costs more OTPM time.
    "expand_chapters": True,
    "otpm_wait_seconds": 70,
    "effort_length": 2,
    "effort_detail": 2,
    "effort_polish": 2,
    "effort_research": 2,
    "expand_passes": 1,
    "chapter_max_tokens": 900,
    "chapter_target_words": 750,
    "do_polish": True,
    "do_continuity": True,
    "live_research": True,
    "google_books_api_key": "",
    "amazon_best_sellers_feed": "https://www.amazon.com/gp/bestsellers/digital-text",
    "research_cache_hours": 12,
    "user_agent": "SlifeStrifePublishing/1.0 (+contact: slife@example.com)",
    "timeout": 20,
    "rate_limit": 1.2,
}


def load_settings():
    s = dict(DEFAULTS)
    if SETTINGS_FILE.exists():
        try:
            s.update(json.loads(SETTINGS_FILE.read_text(encoding="utf-8")))
        except Exception:
            pass
    return s


def save_settings(s):
    SETTINGS_FILE.write_text(json.dumps(s, indent=2), encoding="utf-8")
