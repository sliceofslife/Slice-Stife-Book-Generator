"""LLM layer with multiple backends.

Backends (settings["llm_backend"]):
  - template : no network; improved templates + rule-based humaniser
  - openai   : OpenAI models (OPENAI_API_KEY or settings llm_api_key)
  - groq     : Groq OpenAI-compatible API (GROQ_API_KEY or settings groq_api_key)

When a remote backend is active, generate_book_llm writes a full 12-chapter
manuscript with continuity, then a humanise pass.
"""
from __future__ import annotations

import os, json, re, random, time
from pathlib import Path
from .config import DATA, load_settings

TRACK = DATA / "llm_usage.json"

# ---------------------------------------------------------------------------
# usage tracking
# ---------------------------------------------------------------------------

def _load_track():
    try:
        return json.loads(TRACK.read_text(encoding="utf-8"))
    except Exception:
        return {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0, "cost_usd": 0.0}


def _save_track(t):
    TRACK.parent.mkdir(parents=True, exist_ok=True)
    TRACK.write_text(json.dumps(t, indent=2), encoding="utf-8")


def api_key(backend: str | None = None) -> str:
    s = load_settings()
    backend = backend or s.get("llm_backend", "")

    def _looks_or(k: str) -> bool:
        return k.startswith("sk-or-")

    def _looks_groq(k: str) -> bool:
        return k.startswith("gsk_")

    if backend == "openai":
        k = os.environ.get("OPENAI_API_KEY") or s.get("openai_api_key", "") or ""
        if not k:
            # Only fall back to llm_api_key if it is not clearly another provider
            alt = s.get("llm_api_key", "") or ""
            if alt and not _looks_or(alt) and not _looks_groq(alt):
                k = alt
        return k
    if backend == "groq":
        return os.environ.get("GROQ_API_KEY") or s.get("groq_api_key", "") or ""
    if backend == "openrouter":
        k = os.environ.get("OPENROUTER_API_KEY") or s.get("openrouter_api_key", "") or ""
        if not k:
            alt = s.get("llm_api_key", "") or ""
            if _looks_or(alt) or alt:
                k = alt
        return k
    if backend == "together":
        return os.environ.get("TOGETHER_API_KEY") or s.get("together_api_key", "") or ""
    return ""


# Default models per backend when settings.llm_model does not match the backend
DEFAULT_MODELS = {
    "openrouter": "openrouter/free",
    "groq": "qwen/qwen3.8-27b",
    "openai": "gpt-4o-mini",
    "together": "meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo",
}

BACKEND_BASES = {
    "openai": None,  # official default
    "groq": "https://api.groq.com/openai/v1",
    "openrouter": "https://openrouter.ai/api/v1",
    "together": "https://api.together.xyz/v1",
}


def configured_backends() -> list[str]:
    """Return backends that have a non-empty API key, primary first then fallbacks."""
    s = load_settings()
    primary = (s.get("llm_backend") or s.get("llm_primary") or "").strip()
    raw_fb = s.get("llm_fallbacks") or []
    if isinstance(raw_fb, str):
        raw_fb = [x.strip() for x in raw_fb.split(",") if x.strip()]
    order = []
    for b in [primary, *list(raw_fb)]:
        if b and b != "template" and b not in order:
            order.append(b)
    # Auto-include any other backends that have keys configured
    for b in ("openrouter", "groq", "openai", "together"):
        if b not in order and api_key(b):
            order.append(b)
    return [b for b in order if api_key(b)]


def available(backend: str | None = None) -> bool:
    """True if the given backend (or any configured backend) has a key."""
    if backend:
        if backend == "template":
            return False  # template is not a valid generation backend
        return bool(api_key(backend))
    return bool(configured_backends())


def require_api() -> list[str]:
    """Raise if no generation API is configured. Returns the active chain."""
    chain = configured_backends()
    if not chain:
        raise RuntimeError(
            "No LLM API configured. Add at least one key (OpenRouter, Groq, OpenAI, or Together) "
            "in Settings or the API Setup wizard. Book generation cannot run without a model API."
        )
    return chain


def _model_for(backend: str) -> str:
    s = load_settings()
    model = (s.get("llm_model") or "").strip()
    # If user pointed model at another provider, swap to a sensible default for this backend
    if backend == "openrouter":
        if not model or model.startswith("gpt-4") or "qwen3.8" in model or "llama-3.3-70b-versatile" in model:
            return DEFAULT_MODELS["openrouter"]
        return model
    if backend == "groq":
        if not model or model.startswith("gpt-") or model.startswith("openrouter/") or ":free" in model:
            return DEFAULT_MODELS["groq"]
        return model
    if backend == "openai":
        if not model or "openrouter" in model or "qwen" in model or "llama" in model:
            return DEFAULT_MODELS["openai"]
        return model
    if backend == "together":
        return model or DEFAULT_MODELS["together"]
    return model or DEFAULT_MODELS.get(backend, model)


def _client(backend: str):
    from openai import OpenAI
    key = api_key(backend)
    if not key:
        raise RuntimeError(f"No API key for {backend}")
    base = BACKEND_BASES.get(backend)
    if backend == "openrouter":
        return OpenAI(
            api_key=key,
            base_url=base,
            default_headers={
                "HTTP-Referer": "https://slifestrife.local",
                "X-Title": "Slife Strife Publishing Engine",
            },
        )
    if base:
        return OpenAI(api_key=key, base_url=base)
    return OpenAI(api_key=key)


PRICES = {
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-4o": (2.50, 10.0),
    "qwen/qwen3.8-27b": (0.0, 0.0),
    "openai/gpt-oss-20b": (0.0, 0.0),
    "openai/gpt-oss-120b": (0.0, 0.0),
    "llama-3.3-70b-versatile": (0.0, 0.0),
    "openrouter/free": (0.0, 0.0),
}


def _call_one(backend: str, system: str, user: str, max_tokens: int, temperature: float) -> tuple[str, float]:
    """Single-backend call. Raises on failure."""
    s = load_settings()
    t = _load_track()
    if t["calls"] >= s.get("max_model_calls", 200):
        raise RuntimeError("max_model_calls reached")
    budget = float(s.get("llm_budget_usd", 50) or 50)
    if t["cost_usd"] >= budget > 0 and backend == "openai":
        raise RuntimeError("llm_budget_usd reached")

    model = _model_for(backend)
    tokens = int(max_tokens)
    if backend == "openrouter":
        tokens = max(tokens, 2500)  # reasoning models need headroom

    last_err = None
    for attempt in range(3):
        try:
            client = _client(backend)
            resp = client.chat.completions.create(
                model=model,
                temperature=temperature,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                max_tokens=tokens,
            )
            text = (resp.choices[0].message.content or "").strip()
            u = resp.usage
            pin, pout = PRICES.get(model, (0.0, 0.0)) if backend != "openai" else PRICES.get(model, (0.15, 0.60))
            cost = 0.0
            if backend == "openai" and u:
                cost = (u.prompt_tokens or 0) * pin / 1e6 + (u.completion_tokens or 0) * pout / 1e6
            t.update(
                calls=t["calls"] + 1,
                prompt_tokens=t["prompt_tokens"] + (getattr(u, "prompt_tokens", 0) or 0),
                completion_tokens=t["completion_tokens"] + (getattr(u, "completion_tokens", 0) or 0),
                cost_usd=t["cost_usd"] + cost,
            )
            _save_track(t)
            if not text:
                if attempt < 2 and backend == "openrouter":
                    tokens = min(tokens + 800, 4000)
                    last_err = RuntimeError("empty model response (reasoning consumed tokens)")
                    time.sleep(1.0)
                    continue
                raise RuntimeError("empty model response")
            return text, cost
        except Exception as e:
            last_err = e
            time.sleep(1.2 + attempt * 1.2)
    raise RuntimeError(f"{backend} failed: {last_err}")


def call(system: str, user: str, max_tokens: int = 2200, temperature: float = 0.85) -> tuple[str, float]:
    """Call the primary backend, then fall back through the chain on failure.

    Template backend is not allowed. Requires at least one configured API key.
    """
    chain = require_api()
    errors = []
    for backend in chain:
        try:
            text, cost = _call_one(backend, system, user, max_tokens, temperature)
            # Record which backend succeeded for debugging
            try:
                tr = _load_track()
                tr["last_backend"] = backend
                _save_track(tr)
            except Exception:
                pass
            return text, cost
        except Exception as e:
            errors.append(f"{backend}: {e}")
            continue
    raise RuntimeError(
        "All LLM backends failed. Tried: "
        + " | ".join(errors)
    )


NOVELIST_SYSTEM = (
    "You are a skilled novelist writing for publication. "
    "Write vivid, specific, natural prose with varied sentence length. "
    "Prefer concrete sensory detail over abstract summary. "
    "Never use these AI-sounding words or phrases: delve, tapestry, furthermore, moreover, "
    "in today's fast-paced world, unlock the secrets, game-changer, embark on a journey, "
    "navigate the complexities, a myriad of, it is important to note, at the end of the day. "
    "Do not address the reader. Do not write chapter titles or meta-commentary. "
    "Stay in the narrator's established voice."
)


def otpm_wait(seconds: float | None = None):
    """Pause so free-tier OTPM windows can reset. Configurable via settings."""
    s = load_settings()
    wait = seconds if seconds is not None else float(s.get("otpm_wait_seconds", 70) or 70)
    if wait > 0:
        time.sleep(wait)



def originality_brief(spec: dict) -> dict:
    """Force a fresh premise/hook inside the niche so we do not clone top books."""
    try:
        from .bible import originality_constraints, avoid_list
        constraints = originality_constraints()
        avoid = avoid_list()[:15]
    except Exception:
        constraints = ""
        avoid = []
    system = (
        "You are a creative development editor for commercial ebooks. "
        "Propose a FRESH take inside an existing popular niche — not a copy of bestsellers. "
        "Reply with ONLY valid JSON object with keys: "
        "premise (one sentence), originality_hook (one sentence: the twist that makes it different), "
        "tropes_to_avoid (array of 3 strings), unique_elements (array of 3 concrete particulars: "
        "setting detail, character occupation, or conflict that feels specific not generic), "
        "working_title_ideas (array of 3 short title ideas). No markdown."
    )
    user = (
        f"Genre: {spec.get('genre')}\n"
        f"Niche: {spec.get('niche')}\n"
        f"Market reference titles to differentiate FROM (do not imitate plots): "
        f"{spec.get('reference_signals') or []}\n"
        f"{constraints}\n"
        f"Also avoid sounding like: {avoid}\n"
        "Invent something that would still fit the niche shelf but feel new to a reader who has "
        "already read the obvious books in this space."
    )
    try:
        text, _ = call(system, user, max_tokens=900, temperature=0.9)
        m = re.search(r"\{[\s\S]*\}", text)
        if not m:
            return {}
        data = json.loads(m.group(0))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def outline(spec: dict) -> list[str]:
    n_ch = int(load_settings().get("chapters_per_book") or 12)
    system = (
        f"You are a bestselling novel editor. Output only a numbered {n_ch}-chapter outline. "
        "Each line is one chapter beat: concrete, distinct, rising stakes. No prose. "
        "The outline must serve the originality_hook — do not fall back to generic genre templates."
    )
    try:
        from .bible import bible_card_for_prompt, originality_constraints
        card = bible_card_for_prompt(spec)
        constraints = originality_constraints()
    except Exception:
        card, constraints = "", ""
    chars = ", ".join(c.get("name", "") for c in spec.get("characters") or [])
    user = (
        f"Title: {spec.get('title')}\n"
        f"Genre: {spec.get('genre')} | Niche: {spec.get('niche')}\n"
        f"Premise: {spec.get('premise', '')}\n"
        f"Originality hook (MUST drive the outline): {spec.get('originality_hook', '')}\n"
        f"Unique elements: {spec.get('unique_elements', [])}\n"
        f"Narrator: {spec.get('narrator')}\n"
        f"Characters: {chars}\n"
        f"Structure hint: {spec.get('structure', '')}\n"
        f"Series bible:\n{card}\n\n"
        f"{constraints}\n\n"
        f"Write exactly {n_ch} lines, one per chapter. Each line should name a concrete event "
        "or turning point that could not be swapped into a generic book in this genre without "
        "losing the hook. End with a clear resolution. No introduction, no closing remarks."
    )
    text, _ = call(system, user, max_tokens=1200, temperature=0.75)
    lines = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        line = re.sub(r"^[\d]+[.)\-:\s]+", "", line)
        line = re.sub(r"^[-•*]+\s*", "", line)
        if line:
            lines.append(line)
    while len(lines) < n_ch:
        lines.append(f"Turning point {len(lines)+1}")
    return lines[:n_ch]




def chapter(spec: dict, idx: int, outline_line: str, prev_summary: str, bible_summary: str) -> str:
    chars = ", ".join(
        f"{c.get('name')} ({c.get('role', '')})" for c in (spec.get("characters") or [])
    )
    voice = spec.get("voice_profile") or {}
    target_w = int(load_settings().get("chapter_target_words", 1200) or 1200)
    prev = prev_summary or "This is the opening chapter; establish place and person."
    nl = chr(10)
    user = (
        f"Write Chapter {idx + 1} of the novel '{spec.get('title')}'." + nl +
        f"Genre / niche: {spec.get('genre')} — {spec.get('niche')}" + nl +
        f"This chapter's beat: {outline_line}" + nl +
        f"Narrator: {spec.get('narrator')}" + nl +
        f"Voice notes: {voice}" + nl +
        f"Characters available: {chars}" + nl +
        f"What happened just before: {prev}" + nl +
        f"Facts that must stay consistent:" + nl + str(bible_summary) + nl +
        f"Originality hook to honour: {spec.get('originality_hook', '')}" + nl +
        f"Premise: {spec.get('premise', '')}" + nl + nl +
        f"Write about {target_w} words of continuous scene prose. "
        "Start in the middle of action or observation — no Chapter heading. "
        "Advance the plot according to the beat. Honour the originality hook with specific detail "
        "that could not belong to a generic book in this genre. "
        "End on a concrete image or decision, not a summary."
    )
    mt = int(load_settings().get("chapter_max_tokens", 900) or 900)
    text, _ = call(NOVELIST_SYSTEM, user, max_tokens=min(mt, 900), temperature=0.88)
    text = re.sub(r"^#+\s*Chapter[^\n]*\n+", "", text, flags=re.I)
    text = re.sub(r"^Chapter\s+\d+[^\n]*\n+", "", text, flags=re.I)
    return text.strip()


def expand_chapter(spec: dict, chapter_text: str, chapter_idx: int, outline_line: str) -> str:
    """Second pass: deepen the same scene without new plot points. Raises length toward novella."""
    if not chapter_text or len(chapter_text.split()) < 80:
        return chapter_text
    system = (
        "You are expanding a chapter for publication. Keep the same plot events, order, "
        "and character names. Add sensory detail, interior thought, dialogue beats, and "
        "setting texture. Do not invent a new climax or change the ending. "
        "Avoid AI filler phrases. Return only the expanded chapter prose."
    )
    user = (
        f"Expand Chapter {chapter_idx} of '{spec.get('title')}' "
        f"(beat: {outline_line}). Target roughly {int(load_settings().get('chapter_target_words', 2000) or 2000)}+ words total.\n\n"
        f"{chapter_text[:5500]}"
    )
    try:
        expanded, _ = call(system, user, max_tokens=900, temperature=0.75)
        expanded = re.sub(r"^#+\s*Chapter[^\n]*\n+", "", expanded, flags=re.I)
        # Prefer expanded only if it is meaningfully longer or similar quality
        if len(expanded.split()) >= len(chapter_text.split()) * 0.85:
            return expanded.strip()
    except Exception:
        pass
    return chapter_text


def summarize(spec: dict, idx: int, text: str) -> str:
    text2, _ = call(
        "Summarize in exactly two factual sentences. Names and events only. No style commentary.",
        f"Chapter {idx + 1} of '{spec.get('title')}':\n{text[:3500]}",
        max_tokens=180,
        temperature=0.3,
    )
    return text2.strip()


def polish_chapter(spec: dict, chapter_text: str, chapter_idx: int) -> str:
    """Light line-edit pass: flow, grammar, de-AI. Keeps plot intact."""
    if not chapter_text or len(chapter_text.split()) < 80:
        return chapter_text
    system = (
        "You are a careful line editor for literary fiction. "
        "Improve flow, grammar, and natural voice. Keep every plot event and character name. "
        "Do not add new scenes or change the ending. Remove AI-sounding phrases. "
        "Return only the revised prose."
    )
    user = (
        f"Polish Chapter {chapter_idx} of '{spec.get('title')}' "
        f"(genre: {spec.get('genre')}, narrator: {spec.get('narrator')}).\n\n"
        f"{chapter_text[:6000]}"
    )
    try:
        revised, _ = call(system, user, max_tokens=900, temperature=0.55)
        revised = re.sub(r"^#+\s*Chapter[^\n]*\n+", "", revised, flags=re.I)
        return revised.strip() or chapter_text
    except Exception:
        return chapter_text


def continuity_edit(spec: dict, summaries: list[str], outline_lines: list[str]) -> str:
    """Whole-book continuity pass over summaries. Returns editor notes (not full rewrite)."""
    system = (
        "You are a continuity editor. List only concrete problems: name slips, timeline gaps, "
        "contradictions, weak resolutions. If the book is coherent, say 'No major issues.' "
        "Be brief. Bullet points only."
    )
    body = "\n".join(
        f"Ch{i+1} ({outline_lines[i] if i < len(outline_lines) else ''}): {s}"
        for i, s in enumerate(summaries)
    )
    user = (
        f"Book: {spec.get('title')} ({spec.get('genre')})\n"
        f"Cast: {', '.join(c.get('name','') for c in (spec.get('characters') or []))}\n\n"
        f"{body[:7000]}"
    )
    try:
        notes, _ = call(system, user, max_tokens=500, temperature=0.3)
        return notes.strip()
    except Exception as e:
        return f"(continuity pass skipped: {e})"


def generate_book_llm(spec_dict: dict, cache_dir, expand: bool | None = None) -> tuple:
    """Full pipeline: outline → chapters (write → expand → polish) → summaries → continuity.

    expand: if None, uses settings['expand_chapters'] (default True).
    """
    from .models import BookSpec

    s = load_settings()
    if expand is None:
        expand = bool(s.get("expand_chapters", True))
    expand_passes = int(s.get("expand_passes", 1 if expand else 0) or 0)
    do_polish = bool(s.get("do_polish", True))
    do_continuity = bool(s.get("do_continuity", True))
    qc_floor = int(s.get("qc_floor") or s.get("words_per_book_min") or 20000)

    cache = Path(cache_dir)
    cache.mkdir(parents=True, exist_ok=True)
    keys = (
        "title", "genre", "niche", "narrator", "voice_profile",
        "characters", "structure", "visual_style",
    )
    kwargs = {k: spec_dict[k] for k in keys if k in spec_dict}
    kwargs.setdefault("voice_profile", {})
    kwargs.setdefault("characters", [])
    kwargs.setdefault("structure", "")
    kwargs.setdefault("visual_style", "")
    spec = BookSpec(**kwargs)

    # Mutable prompt dict carries originality fields BookSpec may not define
    prompt_spec = spec.to_dict()
    for extra_k in ("premise", "originality_hook", "unique_elements", "tropes", "reference_signals"):
        if extra_k in spec_dict:
            prompt_spec[extra_k] = spec_dict[extra_k]

    orig_file = cache / "originality.json"
    if orig_file.exists():
        try:
            orig = json.loads(orig_file.read_text(encoding="utf-8"))
        except Exception:
            orig = {}
    else:
        orig = originality_brief(prompt_spec)
        orig_file.write_text(json.dumps(orig, indent=1), encoding="utf-8")
        otpm_wait()
    if orig:
        prompt_spec["premise"] = orig.get("premise") or prompt_spec.get("premise") or ""
        prompt_spec["originality_hook"] = orig.get("originality_hook") or ""
        prompt_spec["unique_elements"] = orig.get("unique_elements") or []
        prompt_spec["tropes"] = orig.get("tropes_to_avoid") or []
        try:
            from .bible import register_originality
            register_originality(prompt_spec)
        except Exception:
            pass

    outline_file = cache / "outline.json"
    if outline_file.exists():
        ol = json.loads(outline_file.read_text(encoding="utf-8"))
    else:
        ol = outline(prompt_spec)
        outline_file.write_text(json.dumps(ol, indent=1), encoding="utf-8")
        otpm_wait()

    try:
        from .bible import bible_card_for_prompt, ingest_chapter_facts
        bible_summary = bible_card_for_prompt(spec.to_dict())
    except Exception:
        bible_summary = f"Genre {spec.genre}; niche {spec.niche}."
        ingest_chapter_facts = None

    chapters, summaries = [], []
    for i, beat in enumerate(ol):
        f = cache / f"chapter_{i + 1:02d}.md"
        if f.exists() and f.stat().st_size > 200:
            body = f.read_text(encoding="utf-8")
        else:
            body = chapter(prompt_spec, i, beat, summaries[-1] if summaries else "", bible_summary)
            otpm_wait()
            for _ep in range(max(0, expand_passes)):
                try:
                    body = expand_chapter(prompt_spec, body, i + 1, beat)
                except Exception:
                    pass
                otpm_wait()
            if do_polish:
                try:
                    body = polish_chapter(prompt_spec, body, i + 1)
                except Exception:
                    pass
                otpm_wait()
            f.write_text(body, encoding="utf-8")
        chapters.append((beat, body))

        sf = cache / f"summary_{i + 1:02d}.txt"
        if sf.exists():
            summaries.append(sf.read_text(encoding="utf-8"))
        else:
            try:
                sm = summarize(prompt_spec, i, body)
            except Exception:
                sm = body[:200].replace("\n", " ") + "…"
            sf.write_text(sm, encoding="utf-8")
            summaries.append(sm)
            if ingest_chapter_facts:
                try:
                    ingest_chapter_facts(spec.title, sm)
                except Exception:
                    pass
            otpm_wait(8)

    # Continuity editor notes
    notes_file = cache / "continuity_notes.txt"
    if notes_file.exists():
        continuity_notes = notes_file.read_text(encoding="utf-8")
    elif do_continuity:
        continuity_notes = continuity_edit(spec.to_dict(), summaries, ol)
        notes_file.write_text(continuity_notes, encoding="utf-8")
        otpm_wait(5)
    else:
        continuity_notes = "(continuity pass disabled by effort settings)"
        notes_file.write_text(continuity_notes, encoding="utf-8")

    parts = [
        f"# {spec.title}\n",
        f"*by {spec.narrator}*\n",
        "## Contents\n",
    ]
    for i, (beat, _) in enumerate(chapters, 1):
        parts.append(f"- Chapter {i}: {beat}")
    parts.append(
        "\n## A Note Before You Begin\n\n"
        "This book is original work. Its people, places, and events are inventions; "
        "any resemblance to real persons or events is coincidence.\n"
    )
    for i, (beat, body) in enumerate(chapters, 1):
        parts.append(f"\n### Chapter {i}: {beat}\n\n{body}\n")
    parts.append(
        "\n---\n\n## About the Author\n\n"
        "Slife Strife is committed to pursuing the highest standards of book development. "
        "Quality takes priority over quantity. Every publication is developed with careful "
        "attention to originality, storytelling, presentation, and the reader's experience.\n"
    )
    text = chr(10).join(parts)

    # Under-length gate toward genre/effort qc_floor
    wc = len(text.split())
    extra_rounds = 0
    while wc < qc_floor and extra_rounds < 2:
        extra_rounds += 1
        lengths = [(i, len(body.split())) for i, (_, body) in enumerate(chapters)]
        lengths.sort(key=lambda x: x[1])
        for i, _ in lengths[: max(3, len(chapters) // 3)]:
            beat, body = chapters[i]
            try:
                body = expand_chapter(prompt_spec, body, i + 1, beat)
                otpm_wait()
                chapters[i] = (beat, body)
                (cache / f"chapter_{i + 1:02d}.md").write_text(body, encoding="utf-8")
            except Exception:
                pass
        # rebuild
        parts = [f"# {spec.title}", f"*by {spec.narrator}*", "", "## Contents", ""]
        for i, (beat, _) in enumerate(chapters, 1):
            parts.append(f"- Chapter {i}: {beat}")
        parts.append("")
        parts.append("## A Note Before You Begin")
        parts.append("")
        parts.append(
            "This book is original work. Its people, places, and events are inventions; "
            "any resemblance to real persons or events is coincidence."
        )
        for i, (beat, body) in enumerate(chapters, 1):
            parts.append("")
            parts.append(f"### Chapter {i}: {beat}")
            parts.append("")
            parts.append(body)
        parts.append("")
        parts.append("---")
        parts.append("")
        parts.append("## About the Author")
        parts.append("")
        parts.append(
            "Slife Strife is committed to pursuing the highest standards of book development. "
            "Quality takes priority over quantity. Every publication is developed with careful "
            "attention to originality, storytelling, presentation, and the reader's experience."
        )
        text = chr(10).join(parts)
        wc = len(text.split())

    text = humanize(text, voice=spec.voice_profile if isinstance(spec.voice_profile, dict) else {})
    spec.word_count = len(text.split())
    spec.chapter_summaries = summaries
    # Persist originality meta for bible
    try:
        meta = {
            "premise": prompt_spec.get("premise"),
            "originality_hook": prompt_spec.get("originality_hook"),
            "tropes": prompt_spec.get("tropes"),
        }
        (cache / "originality.json").write_text(
            __import__("json").dumps({**( __import__("json").loads((cache/"originality.json").read_text()) if (cache/"originality.json").exists() else {}), **{k:v for k,v in meta.items() if v}}, indent=1),
            encoding="utf-8",
        )
    except Exception:
        pass
    (cache / "full.md").write_text(text, encoding="utf-8")
    (cache / "continuity_notes.txt").write_text(continuity_notes, encoding="utf-8")
    return spec, text


# ---------------------------------------------------------------------------
# Rule-based humaniser (always available)
# ---------------------------------------------------------------------------

AI_REPLACEMENTS = [
    (r"\bdelve into\b", "look into"),
    (r"\bdelve\b", "go deeper"),
    (r"\btapestry\b", "pattern"),
    (r"\bin today's fast-paced world\b", "these days"),
    (r"\bunlock the secrets\b", "find out"),
    (r"\bgame-changer\b", "real shift"),
    (r"\bfurthermore\b", "and"),
    (r"\bmoreover\b", "and"),
    (r"\bit is important to note that\b", ""),
    (r"\bit's important to note that\b", ""),
    (r"\bin conclusion\b", "so"),
    (r"\bat the end of the day\b", "in the end"),
    (r"\ba testament to\b", "proof of"),
    (r"\bnavigate the complexities\b", "deal with"),
    (r"\bleverage\b", "use"),
    (r"\brobust\b", "strong"),
    (r"\bseamless\b", "smooth"),
    (r"\bholistic\b", "complete"),
    (r"\bembark on a journey\b", "start"),
    (r"\ba myriad of\b", "many"),
    (r"\bin the realm of\b", "in"),
    (r"\bit goes without saying that\b", ""),
    (r"\bin order to\b", "to"),
]

TEXTURE = [
    "She let the silence sit a moment.",
    "That was the part no one wrote down.",
    "He didn't answer right away.",
    "Outside, the light changed.",
    "It was a small thing, but it stayed with her.",
    "The room held its breath.",
    "None of it felt finished.",
    "She wrote it down anyway.",
]


def humanize(text: str, voice: dict | None = None) -> str:
    """Reduce AI-sounding patterns. Safe on any manuscript."""
    if not text or not text.strip():
        return text

    out = text
    for pat, repl in AI_REPLACEMENTS:
        out = re.sub(pat, repl, out, flags=re.IGNORECASE)

    out = re.sub(r"[ \t]{2,}", " ", out)
    out = re.sub(r"\n{3,}", "\n\n", out)

    paragraphs = out.split("\n\n")
    rng = random.Random(hash(text[:200]) & 0xFFFFFFFF)
    new_paras = []
    for i, p in enumerate(paragraphs):
        new_paras.append(p)
        words = len(p.split())
        if words > 110 and rng.random() < 0.12 and i < len(paragraphs) - 2:
            if not p.strip().startswith("#") and not p.strip().startswith("*"):
                new_paras.append(rng.choice(TEXTURE))
    out = "\n\n".join(new_paras)
    return out.strip() + "\n"


def rewrite_chapter_with_llm(spec: dict, chapter_text: str, chapter_idx: int) -> str:
    if not available() or load_settings().get("llm_backend") == "template":
        return humanize(chapter_text, voice=spec.get("voice_profile"))
    return humanize(
        polish_chapter(spec, chapter_text, chapter_idx),
        voice=spec.get("voice_profile"),
    )
