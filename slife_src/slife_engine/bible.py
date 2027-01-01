"""Series bible — titles, characters, places, plot threads, and avoid-lists
so successive books stay consistent and do not re-use the same material.
"""
from __future__ import annotations

import json
from pathlib import Path
from .config import BIBLE_FILE
from .models import now_iso


def _empty():
    return {
        "books": [],
        "used_concepts": [],
        "used_titles": [],
        "used_premises": [],    # one-line premise fingerprints
        "used_tropes": [],      # tropes already leaned on
        "series": [],
        "characters": {},
        "places": {},
        "open_threads": [],
        "forbidden_beats": [],
    }


def load():
    if BIBLE_FILE.exists():
        try:
            data = json.loads(BIBLE_FILE.read_text(encoding="utf-8"))
            base = _empty()
            base.update(data)
            for k in _empty():
                base.setdefault(k, _empty()[k])
            return base
        except Exception:
            pass
    return _empty()


def save(b):
    BIBLE_FILE.parent.mkdir(parents=True, exist_ok=True)
    BIBLE_FILE.write_text(json.dumps(b, indent=2), encoding="utf-8")


def add_book(spec: dict):
    b = load()
    title = spec.get("title", "")
    if any(x.get("title") == title for x in b["books"]):
        return False, "duplicate title"
    entry = {**spec, "added_at": now_iso(), "status": spec.get("status", "draft")}
    b["books"].append(entry)

    for key in ("niche", "visual_style", "narrator", "title", "structure"):
        val = spec.get(key)
        if val and val not in b["used_concepts"]:
            b["used_concepts"].append(val)

    for c in spec.get("characters") or []:
        name = (c.get("name") or "").strip()
        if not name:
            continue
        if name not in b["used_concepts"]:
            b["used_concepts"].append(name)
        rec = b["characters"].setdefault(
            name,
            {"role": c.get("role", ""), "traits": [], "first_seen": title, "notes": ""},
        )
        if c.get("role") and not rec.get("role"):
            rec["role"] = c["role"]

    if title and title not in b.get("used_titles", []):
        b.setdefault("used_titles", []).append(title)

    # Register niche as a forbidden beat flavour
    niche = spec.get("niche") or ""
    if niche and niche not in b["forbidden_beats"]:
        b["forbidden_beats"].append(niche)

    save(b)
    return True, "added"


def register_place(name: str, description: str = "", book_title: str = ""):
    b = load()
    name = name.strip()
    if not name:
        return
    rec = b["places"].setdefault(
        name, {"description": description, "first_seen": book_title}
    )
    if description and not rec.get("description"):
        rec["description"] = description
    save(b)


def register_thread(thread: str, book_title: str = ""):
    b = load()
    thread = thread.strip()
    if not thread:
        return
    if not any(t.get("text") == thread for t in b["open_threads"]):
        b["open_threads"].append(
            {"text": thread, "opened_in": book_title, "status": "open"}
        )
        save(b)


def close_thread(thread_substr: str):
    b = load()
    for t in b["open_threads"]:
        if thread_substr.lower() in t.get("text", "").lower():
            t["status"] = "closed"
    save(b)


def is_used(concept: str) -> bool:
    return concept.lower() in {c.lower() for c in load().get("used_concepts", [])}


def update_status(title: str, status: str) -> bool:
    b = load()
    for x in b["books"]:
        if x.get("title") == title:
            x["status"] = status
            save(b)
            return True
    return False


def update_book_meta(title: str, **fields) -> bool:
    """Attach chapter summaries, places, threads, etc. after generation."""
    b = load()
    for x in b["books"]:
        if x.get("title") == title:
            x.update(fields)
            save(b)
            return True
    return False


def summary() -> str:
    b = load()
    return (
        f"{len(b['books'])} books, {len(b.get('characters', {}))} characters, "
        f"{len(b.get('places', {}))} places, "
        f"{sum(1 for t in b.get('open_threads', []) if t.get('status') == 'open')} open threads"
    )



def bible_card_for_prompt(spec: dict | None = None, max_chars: int = 1200) -> str:
    """Compact card injected into chapter / outline prompts."""
    b = load()
    lines = []
    titles = b.get("used_titles") or [x.get("title") for x in b.get("books", [])]
    if titles:
        lines.append("Prior titles (do not reuse plots): " + "; ".join(titles[-8:]))
    chars = b.get("characters") or {}
    if chars:
        bits = [f"{n} ({v.get('role', '')})" for n, v in list(chars.items())[:12]]
        lines.append("Known characters: " + "; ".join(bits))
    places = b.get("places") or {}
    if places:
        lines.append("Known places: " + "; ".join(list(places.keys())[:10]))
    open_t = [t["text"] for t in b.get("open_threads", []) if t.get("status") == "open"]
    if open_t:
        lines.append("Open threads: " + "; ".join(open_t[:6]))
    forbidden = b.get("forbidden_beats") or []
    if forbidden:
        lines.append("Avoid rehashing these niches/beats: " + "; ".join(forbidden[-8:]))
    if spec:
        lines.append(
            f"Current book: {spec.get('title')} | {spec.get('genre')} | {spec.get('niche')}"
        )
        cl = ", ".join(c.get("name", "") for c in (spec.get("characters") or []))
        if cl:
            lines.append(f"This book's cast: {cl}")
    text = "\n".join(lines)
    return text[:max_chars]


def ingest_chapter_facts(title: str, summary: str, places: list[str] | None = None):
    """After each chapter, fold summary into open threads / places lightly."""
    b = load()
    for x in b["books"]:
        if x.get("title") == title:
            xs = x.setdefault("chapter_summaries", [])
            if summary and summary not in xs:
                xs.append(summary)
            break
    for p in places or []:
        if p and p not in b["places"]:
            b["places"][p] = {"description": "", "first_seen": title}
    save(b)


def register_originality(spec: dict):
    """Record premise, tropes, and hook so later books must differentiate."""
    b = load()
    premise = (spec.get("premise") or spec.get("originality_hook") or "").strip()
    if premise and premise not in b.get("used_premises", []):
        b.setdefault("used_premises", []).append(premise[:240])
    for tr in spec.get("tropes") or []:
        tr = str(tr).strip()
        if tr and tr not in b.get("used_tropes", []):
            b.setdefault("used_tropes", []).append(tr)
    hook = (spec.get("originality_hook") or "").strip()
    if hook and hook not in b.get("forbidden_beats", []):
        b.setdefault("forbidden_beats", []).append(hook[:200])
    save(b)


def originality_constraints(max_items: int = 12) -> str:
    """Text block injected into prompts: what must NOT be repeated."""
    b = load()
    lines = [
        "ORIGINALITY CONSTRAINTS (do not repeat these):",
        "- Do not clone plots, premises, or character setups already used below.",
        "- Stay in the assigned genre/niche, but invent a FRESH angle, conflict, and protagonist situation.",
        "- Prefer specific sensory detail and local particularity over generic bestseller templates.",
    ]
    titles = b.get("used_titles") or []
    if titles:
        lines.append("Prior titles: " + "; ".join(titles[-8:]))
    premises = b.get("used_premises") or []
    if premises:
        lines.append("Prior premises: " + "; ".join(premises[-6:]))
    tropes = b.get("used_tropes") or []
    if tropes:
        lines.append("Tropes already used (avoid leaning on the same ones): " + "; ".join(tropes[-10:]))
    beats = b.get("forbidden_beats") or []
    if beats:
        lines.append("Forbidden beats/niches already mined: " + "; ".join(beats[-10:]))
    concepts = [c for c in (b.get("used_concepts") or []) if len(str(c)) < 80][-max_items:]
    if concepts:
        lines.append("Other used concepts: " + "; ".join(str(c) for c in concepts))
    return "\n".join(lines)


def avoid_list() -> list[str]:
    b = load()
    out = []
    out.extend(b.get("used_titles") or [])
    out.extend(b.get("used_premises") or [])
    out.extend(b.get("forbidden_beats") or [])
    out.extend(b.get("used_tropes") or [])
    return out
