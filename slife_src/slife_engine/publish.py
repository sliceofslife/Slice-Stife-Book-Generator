"""KDP / retail publish helpers: blurb, keywords, categories, cover brief, checklist."""
from __future__ import annotations

import json
import re
from pathlib import Path


GENRE_BISAC = {
    "Mystery & Thriller": ["FIC022000", "FIC031000"],
    "Romance": ["FIC027000", "FIC027020"],
    "Science Fiction & Fantasy": ["FIC028000", "FIC009000"],
    "Fiction": ["FIC000000", "FIC019000"],
    "Self-Help": ["SEL000000", "SEL016000"],
    "Cooking": ["CKB000000", "CKB101000"],
    "Biography & Memoir": ["BIO000000", "BIO026000"],
    "History": ["HIS000000", "HIS027150"],
    "Young Adult": ["YAF000000", "YAF001000"],
    "Children's Books": ["JUV000000", "JUV001000"],
    "Horror": ["FIC015000"],
    "Literary Fiction": ["FIC019000"],
}


def make_blurb(spec: dict, summaries: list[str] | None = None) -> str:
    title = spec.get("title", "Untitled")
    genre = spec.get("genre", "Fiction")
    niche = spec.get("niche", "")
    narrator = spec.get("narrator", "")
    cast = ", ".join(c.get("name", "") for c in (spec.get("characters") or [])[:4])
    if summaries:
        hook = summaries[0][:180].rstrip(".") + "."
    elif niche:
        hook = f"A {niche.lower()} story that does not let go."
    else:
        hook = ""
    parts = [
        f"{title} is a {genre.lower()} for readers who want atmosphere, momentum, and a finish that earns its quiet.",
        hook,
        f"Told through the voice of {narrator}." if narrator else "",
        f"Featuring {cast}." if cast else "",
        "Original work from Slife Strife Publishing.",
    ]
    return " ".join(p for p in parts if p)


def make_keywords(spec: dict) -> list[str]:
    base = [
        spec.get("genre", "fiction"),
        spec.get("niche", ""),
        "ebook",
        "independent author",
        "Slife Strife",
    ]
    for c in (spec.get("characters") or [])[:3]:
        if c.get("role"):
            base.append(c["role"])
    out, seen = [], set()
    for k in base:
        k = re.sub(r"\s+", " ", (k or "").strip().lower())
        if k and k not in seen and len(k) < 50:
            seen.add(k)
            out.append(k)
    return out[:7]


def make_cover_brief(spec: dict) -> str:
    style = spec.get("visual_style") or "moody, high-contrast, marketable ebook cover"
    return (
        f"Cover brief for '{spec.get('title')}':\n"
        f"- Genre: {spec.get('genre')} / {spec.get('niche')}\n"
        f"- Visual direction: {style}\n"
        f"- Title treatment: large, readable at thumbnail; author 'Slife Strife' smaller beneath\n"
        f"- Avoid clutter; one strong focal image; leave space for Kindle store crop\n"
    )


def make_checklist(spec: dict, files: dict | None = None) -> str:
    files = files or {}
    lines = [
        f"# Publish checklist — {spec.get('title')}",
        "",
        "## Files",
        f"- [ ] EPUB present: {bool(files.get('epub'))}",
        f"- [ ] PDF present: {bool(files.get('pdf'))}",
        f"- [ ] DOCX present: {bool(files.get('docx'))}",
        f"- [ ] Cover image reviewed",
        "",
        "## Metadata",
        f"- [ ] Title: {spec.get('title')}",
        f"- [ ] Author: Slife Strife",
        f"- [ ] Genre: {spec.get('genre')}",
        f"- [ ] Blurb finalized",
        f"- [ ] Keywords (7): set",
        f"- [ ] BISAC / categories chosen",
        "",
        "## KDP / store",
        "- [ ] Manuscript uploaded",
        "- [ ] Cover uploaded (JPEG/TIFF as required)",
        "- [ ] Pricing and territories set",
        "- [ ] Preview checked on phone + tablet",
        "- [ ] ISBN / free KDP ISBN decision",
        "",
        "## Quality",
        "- [ ] QC report PASS",
        "- [ ] Continuity notes reviewed",
        "- [ ] Sample read of chapters 1, midpoint, ending",
    ]
    return "\n".join(lines) + "\n"


def write_publish_pack(spec, text: str, out_dir: Path, files: dict | None = None, summaries: list | None = None) -> Path:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    d = spec.to_dict() if hasattr(spec, "to_dict") else dict(spec)
    summaries = summaries or getattr(spec, "chapter_summaries", None) or d.get("chapter_summaries") or []

    blurb = make_blurb(d, summaries)
    keywords = make_keywords(d)
    bisac = GENRE_BISAC.get(d.get("genre", ""), ["FIC000000"])
    cover_brief = make_cover_brief(d)
    checklist = make_checklist(d, files)

    (out_dir / "blurb.txt").write_text(blurb, encoding="utf-8")
    (out_dir / "keywords.txt").write_text("\n".join(keywords), encoding="utf-8")
    (out_dir / "cover_brief.txt").write_text(cover_brief, encoding="utf-8")
    (out_dir / "publish_checklist.md").write_text(checklist, encoding="utf-8")
    meta = {
        "title": d.get("title"),
        "author": "Slife Strife",
        "genre": d.get("genre"),
        "niche": d.get("niche"),
        "blurb": blurb,
        "keywords": keywords,
        "bisac": bisac,
        "word_count": d.get("word_count") or len((text or "").split()),
        "narrator": d.get("narrator"),
    }
    (out_dir / "kdp_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return out_dir
