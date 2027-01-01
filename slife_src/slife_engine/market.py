"""Market research that does not depend on flaky retailer scrapes.

Strategy (in order)
-------------------
1. Open Library API  — free, stable, no key
2. Google Books API  — one attempt per genre, heavy cache, fail-fast on 429
3. LLM market brief  — uses the user's configured model when web data is thin
4. Curated niche pool — always available; rotated by date + book bible so
   consecutive runs do not repeat the same concepts

Kobo/Amazon HTML scrapes are intentionally not used: they return 403 from most
server IPs and only produced noise and multi-minute freezes.

Research never blocks book generation with "errors" as the main outcome.
It always returns usable niches and a clear note about which sources worked.
"""
from __future__ import annotations

import json, time, hashlib, random, re
from pathlib import Path
from datetime import datetime, timezone
from collections import defaultdict

import requests

from .config import CACHE, load_settings

GENRES = [
    "Fiction", "Mystery & Thriller", "Romance", "Science Fiction & Fantasy",
    "Biography & Memoir", "Cooking", "History", "Self-Help",
    "Children's Books", "Young Adult", "Horror", "Literary Fiction",
]

NICHES: dict[str, list[tuple]] = {
    "Mystery & Thriller": [
        ("Coastal missing-person thriller", 9.2, "high", "medium"),
        ("Small-town police procedural", 8.4, "high", "medium"),
        ("Domestic suspense with a twist", 8.1, "very high", "low"),
        ("Harbor-town blackmail mystery", 8.7, "medium", "high"),
        ("Ferry-route disappearance", 8.9, "medium", "high"),
        ("Island cold-case revival", 8.5, "medium", "high"),
    ],
    "Science Fiction & Fantasy": [
        ("Climate-refugee space opera", 9.0, "medium", "high"),
        ("Archipelago fantasy with tide-magic", 8.8, "medium", "high"),
        ("Post-scarcity AI romance", 7.9, "high", "medium"),
        ("Salt-route generation ship", 8.6, "low", "very high"),
        ("Lighthouse beacon AI", 8.3, "medium", "high"),
        ("Tide-locked colony mystery", 8.4, "medium", "high"),
    ],
    "Romance": [
        ("Small-town second-chance romance", 8.6, "very high", "low"),
        ("Coastal lighthouse keeper romance", 8.9, "medium", "high"),
        ("Bookshop rivals romance", 8.3, "high", "medium"),
        ("Ferry captain and the mainlander", 8.7, "medium", "high"),
        ("Island bakery slow-burn", 8.5, "high", "medium"),
        ("Storm-bound cabin reunion", 8.4, "medium", "high"),
    ],
    "Cooking": [
        ("One-pan weeknight cooking", 8.8, "high", "medium"),
        ("Island pantry: 30-minute meals", 9.1, "medium", "high"),
        ("Preserving the harvest", 7.8, "medium", "high"),
        ("Harbor fish-and-forage cookbook", 8.6, "low", "very high"),
        ("Salt and smoke: coastal grilling", 8.4, "medium", "high"),
    ],
    "Biography & Memoir": [
        ("Working-class island memoir", 8.7, "medium", "high"),
        ("Women lighthouse keepers", 9.0, "low", "very high"),
        ("Ferry captain's life at sea", 8.2, "low", "high"),
        ("Three generations of a fishing family", 8.5, "medium", "high"),
    ],
    "Self-Help": [
        ("Slow mornings: a practical ritual book", 8.5, "very high", "low"),
        ("The one-page reset system", 9.0, "high", "high"),
        ("Habits that survive busy weeks", 8.4, "high", "medium"),
        ("Tide-table productivity", 8.2, "medium", "high"),
    ],
    "History": [
        ("The last lighthouse keepers", 8.9, "low", "very high"),
        ("Prohibition on the ferry routes", 8.3, "medium", "high"),
        ("Shipwreck salvage of the 1920s", 8.1, "medium", "high"),
    ],
    "Fiction": [
        ("Quiet literary coastal novel", 8.0, "high", "medium"),
        ("The quiet year the ferry stopped", 8.6, "medium", "high"),
        ("Interlinked stories of a harbor town", 8.4, "medium", "high"),
    ],
    "Literary Fiction": [
        ("Epistolary ferry correspondence", 8.3, "medium", "high"),
        ("Multi-generational harbor novel", 8.5, "medium", "high"),
        ("A winter on the island", 8.2, "medium", "high"),
    ],
    "Horror": [
        ("Fog-bound island folk horror", 8.7, "medium", "high"),
        ("Lighthouse isolation horror", 8.6, "medium", "high"),
        ("Something under the pier", 8.4, "medium", "high"),
    ],
    "Young Adult": [
        ("Teen summer on the ferry", 8.3, "high", "medium"),
        ("Island found-family adventure", 8.5, "medium", "high"),
    ],
    "Children's Books": [
        ("The little harbor rescue", 7.9, "high", "medium"),
        ("Lighthouse mouse adventures", 8.0, "medium", "high"),
    ],
}


def _cache_key(name: str) -> Path:
    CACHE.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha1(name.encode()).hexdigest()[:16]
    return CACHE / f"{h}.json"


def cached(name: str, ttl_hours: float, fn):
    path = _cache_key(name)
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            age = time.time() - data.get("_ts", 0)
            if age < ttl_hours * 3600:
                return data.get("payload")
        except Exception:
            pass
    payload = fn()
    path.write_text(json.dumps({"_ts": time.time(), "payload": payload}), encoding="utf-8")
    return payload


def _get(url: str, **kw):
    """Single-shot GET. No long retry loops — research must stay responsive."""
    s = load_settings()
    timeout = min(float(s.get("timeout") or 8), 12)
    r = requests.get(
        url,
        headers={
            "User-Agent": s.get("user_agent") or "SlifeStrifePublishing/1.2",
            "Accept": "application/json,text/html,*/*",
            "Accept-Language": "en-US,en;q=0.9",
        },
        timeout=timeout,
        **kw,
    )
    if r.status_code in (429, 403):
        raise RuntimeError(f"{r.status_code} for {url}")
    r.raise_for_status()
    time.sleep(float(s.get("rate_limit") or 0.25))
    return r


def open_library(genre: str = "", limit: int = 12) -> list[dict]:
    q = genre or "fiction"
    subject = {
        "Mystery & Thriller": "mystery",
        "Science Fiction & Fantasy": "science_fiction",
        "Self-Help": "self-help",
        "Biography & Memoir": "biography",
        "Young Adult": "young_adult",
        "Children's Books": "juvenile",
        "Literary Fiction": "literary",
    }.get(genre, genre.lower().replace(" & ", "_").replace(" ", "_"))

    def fetch():
        url = f"https://openlibrary.org/subjects/{subject}.json?limit={limit}"
        try:
            r = _get(url)
            data = r.json()
            works = data.get("works") or []
            out = []
            for w in works:
                title = (w.get("title") or "").strip()
                if not title:
                    continue
                authors = ", ".join(a.get("name", "") for a in (w.get("authors") or [])[:2])
                out.append({
                    "title": title,
                    "authors": authors,
                    "source": "open_library",
                    "genre": genre or "Fiction",
                    "url": "https://openlibrary.org" + (w.get("key") or ""),
                })
            return out
        except Exception:
            url = f"https://openlibrary.org/search.json?q={requests.utils.quote(q)}&limit={limit}"
            r = _get(url)
            docs = r.json().get("docs") or []
            out = []
            for d in docs:
                title = (d.get("title") or "").strip()
                if not title:
                    continue
                authors = ", ".join((d.get("author_name") or [])[:2])
                out.append({
                    "title": title,
                    "authors": authors,
                    "source": "open_library",
                    "genre": genre or "Fiction",
                    "url": "",
                })
            return out

    ttl = float(load_settings().get("research_cache_hours") or 12)
    return cached(f"ol:{subject}:{limit}", ttl, fetch) or []


def google_books(genre: str = "", order: str = "relevance") -> list[dict]:
    def fetch():
        params = {
            "q": f"subject:{genre}" if genre else "ebook",
            "printType": "books",
            "langRestrict": "en",
            "maxResults": 12,
            "orderBy": "newest" if order == "newest" else "relevance",
        }
        key = load_settings().get("google_books_api_key") or ""
        if key:
            params["key"] = key
        r = _get("https://www.googleapis.com/books/v1/volumes", params=params)
        items = r.json().get("items") or []
        out = []
        for it in items:
            info = it.get("volumeInfo") or {}
            title = (info.get("title") or "").strip()
            if not title:
                continue
            out.append({
                "title": title,
                "authors": ", ".join(info.get("authors") or []),
                "source": "google_books",
                "genre": genre or "Fiction",
                "url": (info.get("infoLink") or ""),
            })
        return out

    ttl = float(load_settings().get("research_cache_hours") or 12)
    try:
        return cached(f"gb:{genre}:{order}", ttl, fetch) or []
    except Exception:
        return []


def llm_market_brief(n: int = 6) -> list[dict]:
    """Ask the configured LLM for underserved ebook niches. Never raises to UI."""
    try:
        from . import llm as llm_mod
        if not llm_mod.available() or load_settings().get("llm_backend") in (None, "", "template"):
            return []
        system = (
            "You are an ebook market analyst for indie KDP authors. "
            "Reply with ONLY a JSON array of objects. No markdown, no commentary. "
            "Each object: genre (string), name (niche name), demand_score (0-10), "
            "competition (low|medium|high|very high), originality (low|medium|high|very high), "
            "rationale (one sentence)."
        )
        user = (
            f"Propose {n} commercially plausible, somewhat underserved ebook niches "
            "for English-language Kindle. Prefer coastal, small-town, practical non-fiction, "
            "or distinctive literary angles. Avoid overused billionaire romance and generic self-help."
        )
        text, _ = llm_mod.call(system, user, max_tokens=1200, temperature=0.7)
        m = re.search(r"\[[\s\S]*\]", text)
        if not m:
            return []
        data = json.loads(m.group(0))
        out = []
        for row in data:
            if not isinstance(row, dict):
                continue
            name = (row.get("name") or "").strip()
            genre = (row.get("genre") or "Fiction").strip()
            if not name:
                continue
            out.append({
                "name": name,
                "genre": genre if genre in GENRES or genre in NICHES else "Fiction",
                "demand_score": float(row.get("demand_score") or 8.0),
                "competition": str(row.get("competition") or "medium"),
                "originality": str(row.get("originality") or "high"),
                "rationale": str(row.get("rationale") or "LLM market brief"),
                "source": "llm_brief",
            })
        return out
    except Exception:
        return []


def research_all(prefer_order: str | None = None) -> tuple[dict, dict]:
    """Run research. Always returns quickly usable niches. Status describes sources."""
    if prefer_order is None:
        prefer_order = "newest" if datetime.now(timezone.utc).day % 2 else "relevance"

    results: dict = {"open_library": [], "google_books": [], "llm_brief": []}
    status: dict = {}

    ol_all = []
    for g in ["Mystery & Thriller", "Romance", "Science Fiction & Fantasy", "Self-Help", "Fiction"]:
        try:
            batch = open_library(g)
            ol_all.extend(batch)
            status[f"open_library_{g}"] = f"{len(batch)} titles"
        except Exception as e:
            status[f"open_library_{g}"] = f"skipped: {type(e).__name__}"
    results["open_library"] = ol_all

    gb_all = []
    for g in ["Fiction", "Mystery & Thriller", "Romance"]:
        try:
            batch = google_books(g, order=prefer_order)
            gb_all.extend(batch)
            status[f"google_{g}"] = f"{len(batch)} titles"
        except Exception as e:
            msg = f"{type(e).__name__}: {e}"
            status[f"google_{g}"] = msg
            if "429" in msg:
                status["google"] = "Rate-limited — using other sources."
                break
    results["google_books"] = gb_all

    live_count = len(ol_all) + len(gb_all)
    status["live_titles"] = live_count

    s = load_settings()
    use_llm = bool(s.get("llm_backend") not in (None, "", "template"))
    if use_llm and (live_count < 8 or s.get("research_use_llm", True)):
        brief = llm_market_brief(6)
        results["llm_brief"] = brief
        status["llm_brief"] = f"{len(brief)} niches" if brief else "unavailable"
    else:
        status["llm_brief"] = "skipped (no API or disabled)"

    if live_count == 0 and not results["llm_brief"]:
        status["mode"] = "curated_rotation"
        status["note"] = (
            "Live book APIs returned no titles this run. "
            "Niches come from the curated rotating pool (unique across runs)."
        )
    elif live_count == 0 and results["llm_brief"]:
        status["mode"] = "llm_assisted"
        status["note"] = "Live catalogues thin; niches informed by LLM market brief + rotation."
    else:
        status["mode"] = "live_plus_rotation"
        status["note"] = f"Observed {live_count} catalogue titles; niches blend live signals + rotation."

    return results, status


def _used_concepts() -> set[str]:
    try:
        from . import bible
        data = bible.load()
        used = set()
        for b in data.get("books") or []:
            used.add((b.get("title") or "").lower())
            used.add((b.get("niche") or "").lower())
            used.add((b.get("concept") or "").lower())
        return {u for u in used if u}
    except Exception:
        return set()


def _rotation_seed() -> int:
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    used = "|".join(sorted(_used_concepts())[:20])
    return int(hashlib.sha1(f"{day}:{used}".encode()).hexdigest()[:8], 16)


def select_top_genres(results: dict, n: int = 3) -> list[tuple[str, int]]:
    counts = defaultdict(int)
    for src in ("open_library", "google_books"):
        for row in results.get(src) or []:
            counts[row.get("genre") or "Fiction"] += 1
    if not counts:
        rng = random.Random(_rotation_seed())
        picks = rng.sample(GENRES, min(n, len(GENRES)))
        return [(g, 0) for g in picks]
    ranked = sorted(counts.items(), key=lambda x: (-x[1], x[0]))
    return ranked[:n]


def select_niches(results: dict, genres: list[str] | None = None, n: int = 3) -> list[dict]:
    seed = _rotation_seed()
    rng = random.Random(seed)
    used = _used_concepts()

    candidates = []
    genre_list = genres or list(NICHES.keys())
    for g in genre_list:
        for name, demand, comp, orig in NICHES.get(g, []):
            candidates.append({
                "name": name,
                "genre": g,
                "demand_score": demand,
                "competition": comp,
                "originality": orig,
                "rationale": "",
                "source": "curated",
            })

    for row in results.get("llm_brief") or []:
        candidates.append({
            "name": row["name"],
            "genre": row.get("genre") or "Fiction",
            "demand_score": float(row.get("demand_score") or 8.0),
            "competition": row.get("competition") or "medium",
            "originality": row.get("originality") or "high",
            "rationale": row.get("rationale") or "LLM market brief",
            "source": "llm_brief",
        })

    fresh = [c for c in candidates if c["name"].lower() not in used]
    pool = fresh or candidates
    rng.shuffle(pool)
    pool.sort(
        key=lambda c: (
            0 if c["name"].lower() in used else 1,
            {"very high": 4, "high": 3, "medium": 2, "low": 1}.get(str(c.get("originality")), 2),
            float(c.get("demand_score") or 0),
        ),
        reverse=True,
    )

    picked = []
    seen_genres = set()
    for c in pool:
        if len(picked) >= n:
            break
        if c["genre"] in seen_genres and len(picked) < n - 1:
            continue
        seen_genres.add(c["genre"])
        c = dict(c)
        c["rationale"] = c.get("rationale") or (
            f"Selected from {c['genre']} pool (rotation seed {seed}). "
            f"Originality {c['originality']}, competition {c['competition']}. "
            f"{'Fresh (not previously used).' if c['name'].lower() not in used else 'Reused — pool exhausted.'}"
        )
        c["evidence"] = [
            f"Observed {len(results.get('open_library') or [])} Open Library, "
            f"{len(results.get('google_books') or [])} Google Books; "
            f"{len(results.get('llm_brief') or [])} LLM brief niches."
        ]
        refs = []
        for src in ("open_library", "google_books"):
            for row in (results.get(src) or [])[:40]:
                refs.append(row.get("title"))
                if len(refs) >= 3:
                    break
            if len(refs) >= 3:
                break
        c["reference_signals"] = [r for r in refs if r]
        try:
            from .effort import genre_band
            lo, hi = genre_band(c["genre"])
            c["length_band"] = {"low": lo, "high": hi, "target": (lo + hi) // 2}
        except Exception:
            c["length_band"] = {"low": 40000, "high": 55000, "target": 45000}
        picked.append(c)

    if len(picked) < n:
        for c in pool:
            if any(p["name"] == c["name"] for p in picked):
                continue
            if len(picked) >= n:
                break
            cc = dict(c)
            cc.setdefault("evidence", ["rotation fill"])
            cc.setdefault("reference_signals", [])
            picked.append(cc)

    return picked[:n]


def research_report(results: dict, status: dict, niches: list, path):
    lines = [
        "# Market research report",
        "",
        f"Mode: **{status.get('mode', 'unknown')}**",
        "",
        status.get("note") or "",
        "",
        "## Source status",
    ]
    for k, v in status.items():
        if k in ("mode", "note"):
            continue
        lines.append(f"- {k}: {v}")
    lines += ["", "## Selected niches", ""]
    for n in niches:
        lines.append(
            f"- **{n['genre']}** — {n['name']} "
            f"(demand {n.get('demand_score')}, competition {n.get('competition')}, "
            f"originality {n.get('originality')}, source {n.get('source')})"
        )
        if n.get("rationale"):
            lines.append(f"  - {n['rationale']}")
        if n.get("reference_signals"):
            lines.append(f"  - refs: {', '.join(n['reference_signals'][:3])}")
    lines += ["", "## Sample live titles", ""]
    for src in ("open_library", "google_books"):
        rows = results.get(src) or []
        lines.append(f"### {src} ({len(rows)})")
        for row in rows[:8]:
            lines.append(f"- {row.get('title')} — {row.get('authors', '')}")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("\n".join(lines), encoding="utf-8")
