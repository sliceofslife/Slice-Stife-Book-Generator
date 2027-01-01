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
    # Pause between calls only used when "pacing" is "fixed".
    "otpm_wait_seconds": 70,
    # "auto": read each provider's live rate-limit info and wait only when needed.
    "pacing": "auto",
    "effort_length": 2,
    "effort_detail": 2,
    "effort_polish": 2,
    "effort_research": 2,
    "expand_passes": 1,
    "chapter_max_tokens": 1640,
    # Chapters are written in appended segments of this many words per model call.
    "segment_words": 900,
    # Polish keeps a revised passage only if it is at least this fraction of the original length.
    "polish_min_ratio": 0.95,
    # Whole-book length gate: maximum extra rounds of lengthening the shortest chapters.
    "max_gate_rounds": 4,
    # Extend existing short chapter files (originals are backed up first). Off by default.
    "extend_existing": False,
    # Optional tokens-per-minute limits per provider, e.g. {"groq": 6000}. When set for the
    # provider in use, pauses are sized to the last call instead of otpm_wait_seconds.
    "otpm_limits": {},
    # Save a copy of each chapter after every pass in diagnostics/snapshots/.
    "diagnostic_snapshots": True,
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
