"""Art brief + cover/chapter illustration pipeline.

Cover is generated LAST from a structured art brief (never the full manuscript).
Scope: cover_only | cover_chapters | full_print
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .config import load_settings

PALETTES = {
    "Mystery & Thriller": ((24, 42, 54), (122, 145, 152), (212, 175, 55)),
    "Science Fiction & Fantasy": ((16, 24, 64), (94, 180, 190), (240, 200, 90)),
    "Romance": ((48, 24, 40), (200, 140, 160), (240, 210, 180)),
    "Self-Help": ((245, 242, 235), (60, 90, 110), (180, 120, 60)),
    "Horror": ((20, 16, 18), (90, 70, 70), (160, 40, 40)),
    "Fiction": ((40, 44, 52), (140, 150, 160), (210, 180, 120)),
    "Cooking": ((250, 244, 230), (196, 69, 45), (90, 120, 70)),
}

SCOPE_LABELS = ("Cover only", "Cover + chapter openers", "Full print personality")
SCOPE_IDS = ("cover_only", "cover_chapters", "full_print")

STYLE_LABELS = ("Clean / minimal", "Atmospheric", "Bold / commercial")
STYLE_IDS = ("clean", "atmospheric", "bold")


def _font(size: int):
    for p in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        r"C:\Windows\Fonts\georgia.ttf",
        r"C:\Windows\Fonts\arial.ttf",
    ):
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            pass
    return ImageFont.load_default()


def _palette(genre: str):
    if genre in PALETTES:
        return PALETTES[genre]
    for k, v in PALETTES.items():
        if k.lower() in (genre or "").lower() or (genre or "").lower() in k.lower():
            return v
    return PALETTES["Fiction"]


def build_art_brief(spec, summaries=None, cache_dir=None) -> dict:
    """Compress finished book signals into a short art brief (not full text)."""
    d = spec.to_dict() if hasattr(spec, "to_dict") else dict(spec)
    summaries = list(summaries or getattr(spec, "chapter_summaries", None) or [])
    if not summaries and cache_dir:
        cache_dir = Path(cache_dir)
        for i in range(1, 24):
            sf = cache_dir / f"summary_{i:02d}.txt"
            if sf.exists():
                summaries.append(sf.read_text(encoding="utf-8").strip())
    premise = d.get("premise") or ""
    hook = d.get("originality_hook") or ""
    if cache_dir and (Path(cache_dir) / "originality.json").exists():
        try:
            orig = json.loads((Path(cache_dir) / "originality.json").read_text(encoding="utf-8"))
            premise = premise or orig.get("premise") or ""
            hook = hook or orig.get("originality_hook") or ""
        except Exception:
            pass

    key_moments = []
    for s in summaries[:8]:
        s = re.sub(r"\s+", " ", s).strip()
        if s:
            key_moments.append(s[:180])

    genre = d.get("genre") or "Fiction"
    niche = d.get("niche") or ""
    title = d.get("title") or "Untitled"
    visual = d.get("visual_style") or ""

    cover_prompt = (
        f'Book cover art for a {genre} novel titled "{title}". '
        f"Niche: {niche}. "
        f"Mood: {hook or premise or visual or genre}. "
        f"Style: professional trade paperback cover, no text, no letters, no watermark, "
        f"cinematic composition, single strong focal image, genre-appropriate. "
        f"Key imagery hints: {'; '.join(key_moments[:3]) if key_moments else niche or genre}."
    )

    chapter_prompts = []
    for moment in key_moments:
        chapter_prompts.append(
            f'Atmospheric chapter illustration for {genre} book "{title}", '
            f"scene: {moment}. No text, no letters, soft editorial style, "
            f"consistent with a series look."
        )

    return {
        "title": title,
        "genre": genre,
        "niche": niche,
        "premise": premise,
        "originality_hook": hook,
        "visual_style": visual,
        "key_moments": key_moments,
        "cover_prompt": cover_prompt,
        "chapter_prompts": chapter_prompts,
        "palette": list(_palette(genre)[0]),
    }


def make_local_cover(prompt_or_title: str, dest: Path, width: int = 1024, height: int = 1536) -> bool:
    """Procedural cover — always works offline."""
    try:
        title = prompt_or_title
        if len(title) > 80:
            m = re.search(r'titled\s+"([^"]+)"', title)
            title = m.group(1) if m else title[:60]
        genre = "Fiction"
        for g in PALETTES:
            if g.lower() in prompt_or_title.lower():
                genre = g
                break
        bg, fg, accent = _palette(genre)
        img = Image.new("RGB", (width, height), bg)
        d = ImageDraw.Draw(img)
        seed = int(hashlib.md5(prompt_or_title.encode()).hexdigest()[:8], 16)
        for i in range(8):
            x = (seed >> (i * 3)) % max(width, 1)
            y = (seed >> (i * 5)) % max(height, 1)
            r = 40 + (seed >> (i * 2)) % max(width // 4, 1)
            color = accent if i % 2 == 0 else fg
            try:
                d.ellipse([x - r, y - r, x + r, y + r], outline=color, width=3)
            except Exception:
                pass
        margin = int(min(width, height) * 0.06)
        d.rectangle([margin, margin, width - margin, height - margin], outline=fg, width=4)
        font_big = _font(max(28, width // 18))
        font_sm = _font(max(16, width // 36))
        words = title.split()
        lines, cur = [], ""
        for w in words:
            test = (cur + " " + w).strip()
            if len(test) > 22:
                if cur:
                    lines.append(cur)
                cur = w
            else:
                cur = test
        if cur:
            lines.append(cur)
        y = height // 2 - 20 * max(len(lines), 1)
        for line in lines[:5]:
            bbox = d.textbbox((0, 0), line, font=font_big)
            tw = bbox[2] - bbox[0]
            d.text(((width - tw) // 2, y), line, fill=fg, font=font_big)
            y += (bbox[3] - bbox[1]) + 8
        d.text((width // 2 - 40, height - margin - 40), "Slife Strife", fill=accent, font=font_sm)
        dest = Path(dest)
        dest.parent.mkdir(parents=True, exist_ok=True)
        out = dest if dest.suffix.lower() == ".png" else dest.with_suffix(".png")
        img.save(out, "PNG")
        return out.exists() and out.stat().st_size > 500
    except Exception:
        return False


def make_svg(title, concept, palette, path):
    bg = "#%02x%02x%02x" % palette[0]
    fg = "#%02x%02x%02x" % palette[1]
    accent = "#%02x%02x%02x" % palette[2]
    seed = int(hashlib.md5(concept.encode()).hexdigest()[:6], 16)
    circles = "".join(
        f'<circle cx="{(seed >> (i % 8)) % 1600 + 100}" cy="{(seed >> ((i + 3) % 8)) % 1000 + 100}" '
        f'r="{40 + (seed >> (i % 5)) % 90}" fill="{accent}" opacity="0.25"/>'
        for i in range(6)
    )
    safe_concept = concept[:80].replace("&", "&amp;").replace("<", "&lt;")
    safe_title = title[:60].replace("&", "&amp;").replace("<", "&lt;")
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="1200" viewBox="0 0 1600 1200">'
        f'<rect width="1600" height="1200" fill="{bg}"/>{circles}'
        f'<rect x="80" y="80" width="1440" height="1040" fill="none" stroke="{fg}" stroke-width="3"/>'
        f'<text x="800" y="560" text-anchor="middle" font-family="Georgia, serif" font-size="54" fill="{fg}">{safe_concept}</text>'
        f'<text x="800" y="640" text-anchor="middle" font-family="Georgia, serif" font-size="28" fill="{accent}">{safe_title}</text>'
        f"</svg>"
    )
    Path(path).write_text(svg, encoding="utf-8")


def resolve_scope(scope_level: int) -> str:
    scope_level = max(0, min(2, int(scope_level)))
    return SCOPE_IDS[scope_level]


def generate(
    spec,
    out_dir,
    scope: str = "cover_only",
    style: str = "atmospheric",
    summaries=None,
    cache_dir=None,
    progress=None,
):
    """Generate cover (always) and optional chapter art.

    Returns (illustration_paths, cover_path).
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    brief = build_art_brief(spec, summaries=summaries, cache_dir=cache_dir)
    (out_dir / "art_brief.json").write_text(json.dumps(brief, indent=2), encoding="utf-8")

    from . import image_api

    cover_path = out_dir / "cover.png"
    if progress:
        progress("Building cover from art brief…")

    style_nudge = {
        "clean": "minimal, clean negative space, modern trade design, ",
        "atmospheric": "moody atmospheric lighting, rich texture, ",
        "bold": "high contrast, bold commercial bestseller look, ",
    }.get(style, "")
    cover_prompt = style_nudge + brief["cover_prompt"]

    ok, backend = image_api.generate_image(cover_prompt, cover_path, 1024, 1536)
    if not ok:
        make_local_cover(cover_prompt, cover_path, 1024, 1536)
        backend = "local"
    if progress:
        progress(f"Cover ready via {backend}")

    illus = []
    n_chapters = 0
    if scope == "cover_chapters":
        n_chapters = min(6, len(brief["chapter_prompts"]) or 4)
    elif scope == "full_print":
        n_chapters = min(12, max(8, len(brief["chapter_prompts"]) or 8))

    prompts = list(brief["chapter_prompts"])
    if not prompts and n_chapters:
        prompts = [
            f"Atmospheric vignette for {brief['genre']} novel {brief['title']}, scene {i+1}, no text"
            for i in range(n_chapters)
        ]

    for i in range(n_chapters):
        prompt = style_nudge + (prompts[i] if i < len(prompts) else prompts[-1])
        dest = out_dir / f"chapter_{i+1:02d}.png"
        if progress:
            progress(f"Chapter art {i+1}/{n_chapters}…")
        ok, _b = image_api.generate_image(prompt, dest, 1280, 800)
        if not ok:
            make_local_cover(prompt, dest, 1280, 800)
        if dest.exists():
            illus.append(dest)
            try:
                make_svg(
                    brief["title"],
                    brief["key_moments"][i] if i < len(brief["key_moments"]) else f"Chapter {i+1}",
                    _palette(brief["genre"]),
                    out_dir / f"chapter_{i+1:02d}.svg",
                )
            except Exception:
                pass

    if scope == "full_print":
        notes = out_dir / "print_personality.txt"
        notes.write_text(
            "Print personality pack\n"
            f"Title: {brief['title']}\n"
            f"Genre: {brief['genre']}\n"
            f"Palette RGB primary: {brief['palette']}\n"
            "Suggested: chapter opener images above, running header with title, "
            "ornamental break between scenes, cream stock for paperback if budget allows.\n",
            encoding="utf-8",
        )

    return illus, cover_path if cover_path.exists() else None
