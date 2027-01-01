"""Effort dials + time estimator for generation runs.

Sliding scales (0–4) map to concrete generation behaviour.
Genre-aware length bands keep Recommended output in competitive territory
without forcing 90k novels on free APIs by default.
"""
from __future__ import annotations

from .config import load_settings

SCALE_LABELS = ("Minimal", "Light", "Standard", "Strong", "Maximum")

RECOMMENDED = {
    "effort_length": 2,
    "effort_detail": 3,
    "effort_polish": 3,
    "effort_research": 2,
}

# Competitive length bands by genre (words). Used when research picks a genre.
GENRE_LENGTH_BANDS = {
    "Mystery & Thriller": (45000, 60000),
    "Romance": (40000, 55000),
    "Science Fiction & Fantasy": (50000, 70000),
    "Fiction": (45000, 60000),
    "Literary Fiction": (45000, 60000),
    "Horror": (40000, 55000),
    "Young Adult": (40000, 55000),
    "Self-Help": (25000, 40000),
    "Biography & Memoir": (40000, 55000),
    "History": (35000, 50000),
    "Cooking": (20000, 35000),
    "Children's Books": (5000, 15000),
}
DEFAULT_BAND = (40000, 55000)

# Per-scale multipliers applied on top of genre mid-point
LENGTH_MULT = {
    0: 0.55,   # still above spammy short-read for most genres
    1: 0.75,
    2: 1.00,   # Recommended = genre mid
    3: 1.15,
    4: 1.35,   # Maximum — fuller novel, longer runtime
}

DETAIL = {
    0: {"expand_passes": 1, "label": "one expansion pass"},
    1: {"expand_passes": 1, "label": "one expansion pass"},
    2: {"expand_passes": 2, "label": "two expansion passes"},
    3: {"expand_passes": 2, "label": "two expansion passes"},
    4: {"expand_passes": 3, "label": "three expansion passes"},
}

POLISH = {
    0: {"polish": False, "continuity": False, "label": "no polish"},
    1: {"polish": True, "continuity": False, "label": "line polish"},
    2: {"polish": True, "continuity": False, "label": "line polish"},
    3: {"polish": True, "continuity": True, "label": "polish + continuity"},
    4: {"polish": True, "continuity": True, "label": "polish + continuity"},
}

RESEARCH = {
    0: {"live": False, "label": "offline niches only"},
    1: {"live": False, "label": "offline niches only"},
    2: {"live": True, "label": "live market when available"},
    3: {"live": True, "label": "live market when available"},
    4: {"live": True, "label": "live market + extra genre queries"},
}

API_PROFILES = {
    "template": {"name": "Template (no API)", "otpm": None, "seconds_per_call": 0.05, "wait_between": 0},
    "groq": {"name": "Groq (free tier)", "otpm": 1000, "seconds_per_call": 8, "wait_between": 70},
    "openai": {"name": "OpenAI", "otpm": 30000, "seconds_per_call": 6, "wait_between": 2},
    "together": {"name": "Together.ai", "otpm": 5000, "seconds_per_call": 10, "wait_between": 15},
    "openrouter": {"name": "OpenRouter", "otpm": 5000, "seconds_per_call": 10, "wait_between": 12},
}


def clamp(level: int) -> int:
    return max(0, min(4, int(level)))


def genre_band(genre: str) -> tuple[int, int]:
    if not genre:
        return DEFAULT_BAND
    if genre in GENRE_LENGTH_BANDS:
        return GENRE_LENGTH_BANDS[genre]
    # fuzzy
    g = genre.lower()
    for k, v in GENRE_LENGTH_BANDS.items():
        if k.lower() in g or g in k.lower():
            return v
    return DEFAULT_BAND


def resolve(length: int, detail: int, polish: int, research: int, genre: str | None = None) -> dict:
    length, detail, polish, research = map(clamp, (length, detail, polish, research))
    lo, hi = genre_band(genre or "")
    mid = (lo + hi) // 2
    target_words = int(mid * LENGTH_MULT[length])
    # Floor: never drop fiction-like books into spammy short-read territory at Recommended+
    if length >= 2:
        target_words = max(target_words, lo)
    else:
        target_words = max(target_words, max(12000, int(lo * 0.5)))

    chapters = 12 if target_words < 35000 else (14 if target_words < 55000 else 16)
    words_ch = max(900, target_words // chapters)
    # Chapters are written in appended segments of `segment_words` (default 900).
    # Token budget is per segment: ~1.6 tokens/word + headroom to finish the sentence.
    seg_words = int(load_settings().get("segment_words", 900) or 900)
    segments_per_ch = max(1, -(-words_ch // seg_words))
    max_tokens = int(seg_words * 1.6) + 200

    D, P, R = DETAIL[detail], POLISH[polish], RESEARCH[research]
    expand_passes = D["expand_passes"]
    do_polish = P["polish"]
    do_continuity = P["continuity"]
    # segments to write + polish chunks (~700 words each) when polishing
    calls_per_ch = segments_per_ch + (max(1, -(-words_ch // 700)) if do_polish else 0)
    total_calls = 1 + chapters * calls_per_ch + chapters + (1 if do_continuity else 0) + 1  # +originality brief

    return {
        "length_level": length,
        "detail_level": detail,
        "polish_level": polish,
        "research_level": research,
        "genre": genre or "",
        "band_low": lo,
        "band_high": hi,
        "words_per_chapter": words_ch,
        "max_tokens": max_tokens,
        "segments_per_chapter": segments_per_ch,
        "expand_passes": expand_passes,
        "expand_chapters": expand_passes > 0,
        "polish": do_polish,
        "continuity": do_continuity,
        "live_research": R["live"],
        "chapters": chapters,
        "target_words": target_words,
        "qc_floor": int(target_words * 0.85),
        "estimated_calls": total_calls,
        "labels": {
            "length": f"~{target_words} words ({chapters} ch × ~{words_ch})",
            "detail": D["label"],
            "polish": P["label"],
            "research": R["label"],
        },
    }


def estimate_minutes(resolved: dict, backends: list[str] | None = None) -> dict:
    """Time estimate for the effort dials.

    Policy:
    - Effort never *requires* more than 2 APIs (primary + fallback).
    - Estimates are computed for a 2-API chain by default.
    - If the user configured more than 2, show times/hints for that count
      (extra keys mainly improve reliability / failover, with a modest wait relief).
    """
    s = load_settings()
    if not backends:
        backends = [s.get("llm_backend") or "openrouter"]
    backends = [b for b in backends if b and b != "template"]
    if not backends:
        backends = ["openrouter"]

    n_backends = len(backends)
    # Baseline planning count: always up to 2 unless user has more configured
    planning_n = max(2, n_backends) if n_backends > 2 else 2
    # For wait math: 1 key = full waits; 2 keys = normal; 3+ = slightly less idle (failover)
    if n_backends <= 1:
        wait_scale = 1.0
    elif n_backends == 2:
        wait_scale = 0.92
    else:
        wait_scale = 0.85

    profiles = [API_PROFILES.get(b, API_PROFILES["openrouter"]) for b in backends]
    primary = profiles[0]
    # Time against primary; extra APIs only scale wait slightly (failover, not parallel write)
    # Use the user's ACTUAL pause setting (one source of truth), not the profile table.
    configured = s.get("otpm_wait_seconds")
    if str(s.get("pacing", "auto")).lower() == "auto":
        base_wait = {"groq": 8.0, "openrouter": 4.0}.get(backends[0], 2.0)
    else:
        base_wait = primary["wait_between"] if configured in (None, "") else float(configured)
    wait = base_wait * wait_scale
    per_call = primary["seconds_per_call"]
    calls = resolved["estimated_calls"]
    heavy = resolved["chapters"] * resolved.get(
        "segments_per_chapter", 1 + resolved["expand_passes"]) + (
        resolved["chapters"] * max(1, -(-resolved["words_per_chapter"] // 700)) if resolved["polish"] else 0)
    heavy = min(heavy, calls)
    light = max(0, calls - heavy)
    seconds = heavy * (per_call + wait) + light * (per_call + min(wait, 10))
    if all(p.get("otpm") is None for p in profiles):
        seconds = calls * 0.05
    minutes = max(1.0, seconds / 60)

    # Messaging: never ask for more than 2 APIs as a requirement
    apis_suggested = 2
    if n_backends <= 0:
        apis_hint = "2 free APIs recommended (primary + fallback) · none configured"
    elif n_backends == 1:
        apis_hint = "2 free APIs recommended · you have 1 (fallback will help rate-limits)"
    elif n_backends == 2:
        apis_hint = f"using your 2 APIs ({' + '.join(backends)})"
    else:
        apis_hint = f"using your {n_backends} APIs ({' + '.join(backends)})"

    return {
        "backends": backends,
        "minutes_low": round(minutes * 0.85, 1),
        "minutes_high": round(minutes * 1.35, 1),
        "minutes": round(minutes, 1),
        "calls": calls,
        "target_words": resolved["target_words"],
        "qc_floor": resolved["qc_floor"],
        "apis_suggested": apis_suggested,
        "apis_configured": n_backends,
        "apis_hint": apis_hint,
        "summary": (
            f"~{round(minutes * 0.85)}–{round(minutes * 1.35)} min · "
            f"~{resolved['target_words']} words (floor {resolved['qc_floor']}) · "
            f"~{calls} model calls · pause {round(wait)}s between calls · {apis_hint}"
        ),
    }


def apply_to_settings(resolved: dict) -> dict:
    s = load_settings()
    s["expand_chapters"] = resolved["expand_chapters"]
    s["expand_passes"] = resolved["expand_passes"]
    s["words_per_book_min"] = resolved["qc_floor"]
    s["words_per_book_max"] = int(resolved["target_words"] * 1.25)
    s["chapters_per_book"] = resolved["chapters"]
    s["effort_length"] = resolved["length_level"]
    s["effort_detail"] = resolved["detail_level"]
    s["effort_polish"] = resolved["polish_level"]
    s["effort_research"] = resolved["research_level"]
    s["chapter_max_tokens"] = resolved["max_tokens"]
    s["chapter_target_words"] = resolved["words_per_chapter"]
    s["do_polish"] = resolved["polish"]
    s["do_continuity"] = resolved["continuity"]
    s["live_research"] = resolved["live_research"]
    s["qc_floor"] = resolved["qc_floor"]
    s["target_words"] = resolved["target_words"]
    if resolved.get("genre"):
        s["last_genre"] = resolved["genre"]
    return s
