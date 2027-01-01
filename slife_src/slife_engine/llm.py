"""LLM layer with multiple backends.

Backends (settings["llm_backend"]):
  - template : no network; improved templates + rule-based humaniser
  - openai   : OpenAI models (OPENAI_API_KEY or settings llm_api_key)
  - groq     : Groq OpenAI-compatible API (GROQ_API_KEY or settings groq_api_key)

When a remote backend is active, generate_book_llm writes the manuscript in
appended segments, logs everything to the Production Black Box, and reports
whether the target length was actually met.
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


_RUN = {"calls": 0}
_last_meta: dict = {}


def reset_run_counter():
    """Per-run call counter (max_model_calls is per book run, not lifetime)."""
    _RUN["calls"] = 0


_THINK_RE = re.compile(r"<think>[\s\S]*?(</think>|$)", re.I)


def _strip_reasoning(text: str) -> str:
    """Remove <think>…</think> blocks some models (e.g. Qwen3) emit before the answer."""
    return _THINK_RE.sub("", text or "").strip()


def _retry_after(exc) -> float | None:
    try:
        resp = getattr(exc, "response", None)
        h = getattr(resp, "headers", None) or {}
        v = h.get("retry-after") or h.get("Retry-After")
        return float(v) if v else None
    except Exception:
        return None


def _bb():
    try:
        from . import blackbox
        return blackbox.current()
    except Exception:
        return None


def _call_one(backend: str, system: str, user: str, max_tokens: int, temperature: float,
              stage: str = "") -> tuple[str, float, dict]:
    """Single-backend call. Raises on failure. Returns (text, cost, meta)."""
    s = load_settings()
    t = _load_track()
    if _RUN["calls"] >= int(s.get("max_model_calls", 400) or 400):
        raise RuntimeError("max_model_calls reached for this run")
    budget = float(s.get("llm_budget_usd", 50) or 50)
    if t["cost_usd"] >= budget > 0 and backend == "openai":
        raise RuntimeError("llm_budget_usd reached")

    model = _model_for(backend)
    tokens = int(max_tokens)
    if backend == "openrouter":
        tokens = max(tokens, 2500)  # reasoning models need headroom

    last_err = None
    bb = _bb()
    for attempt in range(3):
        t0 = time.monotonic()
        try:
            client = _client(backend)
            kwargs = dict(
                model=model,
                temperature=temperature,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                max_tokens=tokens,
            )
            comp = client.chat.completions
            if hasattr(comp, "with_raw_response"):
                raw_resp = comp.with_raw_response.create(**kwargs)
                _record_rate_headers(backend, getattr(raw_resp, "headers", {}) or {})
                resp = raw_resp.parse()
            else:
                resp = comp.create(**kwargs)
            _RUN["calls"] += 1
            _RATE.setdefault(backend, {})["last_call_end"] = time.monotonic()
            raw = resp.choices[0].message.content or ""
            finish = getattr(resp.choices[0], "finish_reason", None) or ""
            text = _strip_reasoning(raw)
            u = resp.usage
            pin, pout = PRICES.get(model, (0.0, 0.0)) if backend != "openai" else PRICES.get(model, (0.15, 0.60))
            cost = 0.0
            if backend == "openai" and u:
                cost = (u.prompt_tokens or 0) * pin / 1e6 + (u.completion_tokens or 0) * pout / 1e6
            t = _load_track()
            t.update(
                calls=t["calls"] + 1,
                prompt_tokens=t["prompt_tokens"] + (getattr(u, "prompt_tokens", 0) or 0),
                completion_tokens=t["completion_tokens"] + (getattr(u, "completion_tokens", 0) or 0),
                cost_usd=t["cost_usd"] + cost,
            )
            _save_track(t)
            meta = {
                "backend": backend, "model": model, "stage": stage, "attempt": attempt + 1,
                "seconds": round(time.monotonic() - t0, 2), "max_tokens": tokens,
                "prompt_chars": len(system) + len(user),
                "prompt_tokens": getattr(u, "prompt_tokens", 0) or 0,
                "completion_tokens": getattr(u, "completion_tokens", 0) or 0,
                "finish_reason": finish, "truncated": finish == "length",
                "reasoning_stripped": len(raw) - len(text) > 20,
                "words_out": len(text.split()), "ok": bool(text),
            }
            meta["rate"] = {k: v for k, v in _RATE.get(backend, {}).items() if k != "last_call_end"}
            if bb:
                bb.llm_call(**meta)
            if not text:
                if attempt < 2:
                    tokens = min(tokens + 800, 6000)
                    last_err = RuntimeError("empty model response (reasoning consumed tokens?)")
                    time.sleep(1.0)
                    continue
                raise RuntimeError("empty model response")
            return text, cost, meta
        except Exception as e:
            last_err = e
            wait = _retry_after(e)
            if wait is None:
                wait = 1.2 + attempt * 1.2
                if "429" in str(e) or "rate" in str(e).lower():
                    wait = 20 + attempt * 20
            wait = min(wait, 120)
            if bb:
                bb.error(f"{stage or 'call'} via {backend} (attempt {attempt + 1})", e)
                bb.waited(wait, "retry backoff")
            time.sleep(wait)
    raise RuntimeError(f"{backend} failed: {last_err}")


def call_meta(system: str, user: str, max_tokens: int = 2200, temperature: float = 0.85,
              stage: str = "") -> tuple[str, float, dict]:
    """Like call() but also returns metadata (backend, finish_reason, tokens...)."""
    global _last_meta
    chain = require_api()
    errors = []
    bb = _bb()
    for n, backend in enumerate(chain):
        if _RATE.get(backend, {}).get("day_requests_remaining") == 0 and n < len(chain) - 1:
            errors.append(f"{backend}: daily request allowance used up")
            continue
        try:
            text, cost, meta = _call_one(backend, system, user, max_tokens, temperature, stage)
            meta["fallback"] = n > 0
            if n > 0 and bb:
                bb.event("fallback_used", stage=stage, backend=backend, failed=[e.split(":")[0] for e in errors])
            try:
                tr = _load_track()
                tr["last_backend"] = backend
                _save_track(tr)
            except Exception:
                pass
            _last_meta = meta
            return text, cost, meta
        except Exception as e:
            errors.append(f"{backend}: {e}")
            continue
    raise RuntimeError("All LLM backends failed. Tried: " + " | ".join(errors))


def call(system: str, user: str, max_tokens: int = 2200, temperature: float = 0.85) -> tuple[str, float]:
    """Call the primary backend, then fall back through the chain on failure."""
    text, cost, _ = call_meta(system, user, max_tokens, temperature)
    return text, cost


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


# ---------------------------------------------------------------------------
# Live rate-limit awareness (read from the provider, not hardcoded)
# ---------------------------------------------------------------------------
# Groq returns these headers on EVERY response (per its docs):
#   x-ratelimit-limit-requests / remaining-requests / reset-requests -> requests per DAY
#   x-ratelimit-limit-tokens / remaining-tokens / reset-tokens       -> tokens per MINUTE
# OpenRouter free models send no headers on success; GET /api/v1/key reports the
# free-model daily request counter. Their per-minute request cap (documented: 20/min)
# is only signalled by a 429 with Retry-After / X-RateLimit-Reset.
_RATE: dict = {}

# Minimum spacing between calls when the provider tells us nothing (documented RPMs).
MIN_SPACING = {"groq": 6.5, "openrouter": 3.2, "openai": 0.5, "together": 1.0}


def _parse_duration(v) -> float | None:
    """'7.66s' -> 7.66, '2m59.56s' -> 179.56, '1h2m' -> 3720, '350ms' -> 0.35"""
    if v is None:
        return None
    v = str(v).strip()
    try:
        return float(v)
    except ValueError:
        pass
    total, found = 0.0, False
    for num, unit in re.findall(r"([\d.]+)(ms|h|m|s)", v):
        found = True
        total += float(num) * {"ms": 0.001, "h": 3600, "m": 60, "s": 1}[unit]
    return total if found else None


def _record_rate_headers(backend: str, headers) -> None:
    def h(name):
        try:
            return headers.get(name)
        except Exception:
            return None
    info = _RATE.setdefault(backend, {})
    for key, name, conv in (
        ("tpm_limit", "x-ratelimit-limit-tokens", float),
        ("tpm_remaining", "x-ratelimit-remaining-tokens", float),
        ("tpm_reset_s", "x-ratelimit-reset-tokens", _parse_duration),
        ("day_requests_limit", "x-ratelimit-limit-requests", float),
        ("day_requests_remaining", "x-ratelimit-remaining-requests", float),
        ("day_requests_reset_s", "x-ratelimit-reset-requests", _parse_duration),
    ):
        val = h(name)
        if val is not None:
            try:
                info[key] = conv(val)
            except Exception:
                pass
    info["seen_at"] = time.monotonic()


def rate_status() -> dict:
    """What we currently know about each provider's limits (for UI/diagnostics)."""
    return {b: {k: v for k, v in d.items() if k not in ("last_call_end", "seen_at")}
            for b, d in _RATE.items()}


def smart_wait_seconds(backend: str | None, next_tokens: int) -> tuple[float, str]:
    """How long to wait before the next call, based on what the provider reported."""
    info = _RATE.get(backend or "", {})
    spacing = MIN_SPACING.get(backend or "", 2.0)
    since = time.monotonic() - info.get("last_call_end", 0)
    wait, why = max(0.0, spacing - since), "minimum spacing for requests-per-minute"
    rem, reset = info.get("tpm_remaining"), info.get("tpm_reset_s")
    if rem is not None and reset is not None:
        elapsed = time.monotonic() - info.get("seen_at", time.monotonic())
        if rem < next_tokens and reset - elapsed > wait:
            wait, why = reset - elapsed + 0.5, f"token window nearly used ({int(rem)} left)"
    return min(wait, 90.0), why


def check_daily_capacity(calls_needed: int) -> list[str]:
    """Before a run: warn if a provider's DAILY request allowance can't cover the book.

    Uses OpenRouter GET /api/v1/key (free_model_daily_requests) and the last Groq headers
    seen. Never logs or returns the key itself.
    """
    warnings = []
    chain = configured_backends()
    if "openrouter" in chain:
        try:
            import requests
            r = requests.get("https://openrouter.ai/api/v1/key",
                             headers={"Authorization": f"Bearer {api_key('openrouter')}"}, timeout=10)
            fm = (r.json().get("data") or {}).get("free_model_daily_requests") or {}
            if fm:
                _RATE.setdefault("openrouter", {}).update(
                    day_requests_limit=fm.get("limit"), day_requests_remaining=fm.get("remaining"))
        except Exception:
            pass
    total_left = 0
    known = False
    for b in chain:
        info = _RATE.get(b, {})
        left = info.get("day_requests_remaining")
        if left is not None:
            known = True
            total_left += int(left)
            if left < calls_needed:
                warnings.append(f"{b}: {int(left)} requests left today; this book needs about {calls_needed}.")
        else:
            total_left = None if not known else total_left
    if known and total_left is not None and total_left < calls_needed:
        warnings.append("All providers together may run out of daily requests before the book is finished. "
                        "It will save progress; run again after the daily reset to continue.")
    return warnings


def otpm_wait(seconds: float | None = None, reason: str = "rate-limit pacing"):
    """Pause between calls so free-tier output-token-per-minute windows can reset.

    Priority:
      1. explicit `seconds`
      1b. settings["pacing"] == "auto" (default): use the provider's own live rate-limit
          headers; only wait when the token window is nearly used or for request spacing
      2. settings["otpm_limits"][backend] (tokens/minute) -> wait only as long as the
         last call's output actually requires
      3. settings["otpm_wait_seconds"] fixed pause (0 is respected = no pause)
    """
    s = load_settings()
    if seconds is not None:
        wait = float(seconds)
    elif str(s.get("pacing", "auto")).lower() == "auto":
        _, seg_tokens = _segment_settings()
        wait, reason = smart_wait_seconds(_last_meta.get("backend"), seg_tokens + 2000)
    else:
        limits = s.get("otpm_limits") or {}
        backend = _last_meta.get("backend")
        lim = limits.get(backend) if isinstance(limits, dict) else None
        if lim and _last_meta:
            need = 60.0 * float(_last_meta.get("completion_tokens") or 0) / float(lim)
            wait = max(0.0, need - float(_last_meta.get("seconds") or 0))
        else:
            v = s.get("otpm_wait_seconds", 70)
            wait = float(70 if v is None or v == "" else v)
    if wait > 0:
        bb = _bb()
        if bb:
            bb.waited(wait, reason)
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




# ---------------------------------------------------------------------------
# Chapter writing: bounded segments that APPEND, never rewrite
# ---------------------------------------------------------------------------

_SENT_END = re.compile(r"[.?!\u2026][\"'\u201d\u2019)]*(?=\s|$)")


def _wc(text: str | None) -> int:
    return len((text or "").split())


def _ends_cleanly(text: str | None) -> bool:
    from .blackbox import ends_cleanly
    return ends_cleanly(text)


def trim_to_last_sentence(text: str) -> str:
    """Cut a truncated passage back to its last complete sentence."""
    t = (text or "").rstrip()
    if _ends_cleanly(t):
        return t
    last = None
    for m in _SENT_END.finditer(t):
        last = m
    if last and last.end() > len(t) * 0.5:
        return t[: last.end()].rstrip()
    return t


def _strip_heading(text: str) -> str:
    text = re.sub(r"^#+\s*Chapter[^\n]*\n+", "", text or "", flags=re.I)
    text = re.sub(r"^Chapter\s+\d+[^\n]*\n+", "", text, flags=re.I)
    return text.strip()


def _atomic_write(path: Path, text: str):
    path = Path(path)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def _segment_settings() -> tuple[int, int]:
    s = load_settings()
    seg_words = int(s.get("segment_words", 900) or 900)
    seg_words = max(300, min(seg_words, 2500))
    # ~1.35 tokens per English word plus headroom so the model can finish its sentence
    tokens = max(int(s.get("chapter_max_tokens", 0) or 0), int(seg_words * 1.6) + 200)
    return seg_words, tokens


def _last_words(text: str, n: int = 400) -> str:
    w = (text or "").split()
    return " ".join(w[-n:])


def grow_chapter(spec: dict, idx: int, outline_line: str, body: str, target_words: int,
                 prev_summary: str = "", bible_summary: str = "", max_segments: int | None = None,
                 stage: str = "draft") -> str:
    """Write (or extend) chapter idx (0-based) in bounded segments until target_words.

    Each segment continues from the exact end of the existing text and is appended.
    Nothing already written is replaced. Truncated segments are trimmed to their last
    complete sentence so chapters never stop mid-word.
    """
    from . import blackbox
    bb = blackbox.current()
    seg_words, seg_tokens = _segment_settings()
    body = (body or "").strip()
    if max_segments is None:
        max_segments = max(2, -(-target_words // seg_words) + 2)

    chars = ", ".join(f"{c.get('name')} ({c.get('role', '')})" for c in (spec.get("characters") or []))
    voice = spec.get("voice_profile") or {}
    prev = prev_summary or "This is the opening chapter; establish place and person."
    nl = "\n"
    context = (
        f"Novel: '{spec.get('title')}' — {spec.get('genre')} / {spec.get('niche')}" + nl +
        f"Chapter {idx + 1} beat (must actually happen on the page): {outline_line}" + nl +
        f"Narrator: {spec.get('narrator')}" + nl +
        f"Voice notes: {voice}" + nl +
        f"Characters available: {chars}" + nl +
        f"What happened in the previous chapter: {prev}" + nl +
        f"Facts that must stay consistent:" + nl + str(bible_summary) + nl +
        f"Originality hook: {spec.get('originality_hook', '')}" + nl +
        f"Premise: {spec.get('premise', '')}"
    )

    segs = 0
    stalls = 0
    while _wc(body) < target_words * 0.95 and segs < max_segments:
        remaining = target_words - _wc(body)
        want = min(seg_words, max(250, remaining))
        final = remaining <= seg_words * 1.15
        n_total = max(1, -(-target_words // seg_words))
        part = min(n_total, _wc(body) // seg_words + 1)
        if not body:
            instr = (
                f"Write the opening ~{want} words of this chapter as continuous scene prose. "
                "Start in the middle of action or observation — no heading. Use dialogue where "
                "characters are present. "
                + ("Complete the chapter's beat and end on a concrete image or decision."
                   if final else
                   f"This is part 1 of about {n_total}: set the beat in motion but do NOT resolve "
                   "it and do NOT write a closing line.")
            )
            user = context + nl + nl + instr
        else:
            instr = (
                f"Continue the chapter from EXACTLY where the text below stops. Write ~{want} new "
                "words. Do not repeat or summarise what is already written; do not restart the "
                "scene; move the beat forward with new action, dialogue and consequences. "
                + ("This is the final part: bring the beat to its end on the page and finish on a "
                   "concrete image or decision (not a summary or aphorism)."
                   if final else
                   f"This is part {part} of about {n_total}: do NOT conclude the chapter.")
            )
            user = (context + nl + nl + instr + nl + nl +
                    "TEXT SO FAR (ending):" + nl + "…" + _last_words(body, 450))
        before = body
        try:
            text, _, meta = call_meta(NOVELIST_SYSTEM, user, max_tokens=seg_tokens,
                                      temperature=0.88, stage=f"{stage}:ch{idx + 1}")
        except Exception as e:
            if bb:
                bb.error(f"{stage} chapter {idx + 1} segment {segs + 1}", e)
            raise
        segs += 1
        text = _strip_heading(text)
        truncated = bool(meta.get("truncated")) or not _ends_cleanly(text)
        if truncated:
            text = trim_to_last_sentence(text)
        added = _wc(text)
        if added < 40:
            stalls += 1
        else:
            body = (body + "\n\n" + text).strip() if body else text
        if bb:
            bb.metric(chapter=idx + 1, stage=f"{stage}-segment{segs}", backend=meta.get("backend"),
                      model=meta.get("model"), seconds=meta.get("seconds"),
                      prompt_tokens=meta.get("prompt_tokens"),
                      completion_tokens=meta.get("completion_tokens"),
                      finish_reason=meta.get("finish_reason"), target_words=target_words,
                      words_before=_wc(before), words_after=_wc(body),
                      net_change=_wc(body) - _wc(before), accepted=added >= 40,
                      truncated=truncated, ends_cleanly=_ends_cleanly(body),
                      note="trimmed to last full sentence" if truncated else "")
            bb.revision(idx + 1, f"{stage}{segs}", before, body, accepted=added >= 40)
        if stalls >= 2:
            if bb:
                bb.event("stall", chapter=idx + 1, note="model returned almost nothing twice")
            break
        if _wc(body) < target_words * 0.95 and segs < max_segments:
            otpm_wait(reason=f"between segments ch{idx + 1}")
    return trim_to_last_sentence(body)


def chapter(spec: dict, idx: int, outline_line: str, prev_summary: str, bible_summary: str) -> str:
    """Write one chapter to settings['chapter_target_words'] in appended segments."""
    target_w = int(load_settings().get("chapter_target_words", 1200) or 1200)
    return grow_chapter(spec, idx, outline_line, "", target_w, prev_summary, bible_summary)


def expand_chapter(spec: dict, chapter_text: str, chapter_idx: int, outline_line: str,
                   target_words: int | None = None) -> str:
    """Lengthen a chapter by APPENDING continuation; never shortens or rewrites.

    chapter_idx is 1-based (kept for compatibility with older callers).
    """
    if not chapter_text or _wc(chapter_text) < 80:
        return chapter_text
    tgt = target_words or int(load_settings().get("chapter_target_words", 2000) or 2000)
    tgt = max(tgt, _wc(chapter_text) + 300) if _wc(chapter_text) >= tgt else tgt
    try:
        out = grow_chapter(spec, chapter_idx - 1, outline_line, chapter_text, tgt, stage="expand",
                           max_segments=max(1, -(-(tgt - _wc(chapter_text)) // _segment_settings()[0]) + 1))
        return out if _wc(out) >= _wc(chapter_text) else chapter_text
    except Exception:
        return chapter_text


def summarize(spec: dict, idx: int, text: str) -> str:
    # Use beginning AND end so the summary reflects how the chapter actually finishes
    body = text if len(text) <= 5000 else text[:2500] + "\n…\n" + text[-2500:]
    text2, _, _ = call_meta(
        "Summarize in exactly two factual sentences. Names and events only. No style commentary.",
        f"Chapter {idx + 1} of '{spec.get('title')}':\n{body}",
        max_tokens=300,
        temperature=0.3,
        stage=f"summary:ch{idx + 1}",
    )
    return text2.strip()


def _chunks(text: str, max_words: int = 700) -> list[str]:
    paras = [p for p in re.split(r"\n\s*\n", text or "") if p.strip()]
    out, cur = [], []
    for p in paras:
        if cur and _wc("\n\n".join(cur + [p])) > max_words:
            out.append("\n\n".join(cur))
            cur = []
        cur.append(p)
    if cur:
        out.append("\n\n".join(cur))
    return out


def polish_chapter(spec: dict, chapter_text: str, chapter_idx: int) -> str:
    """Length-preserving line edit, done in small chunks.

    A polished chunk is kept only if it is at least `polish_min_ratio` (default 0.95) as
    long as the original chunk, was not truncated, and ends on a full sentence.
    Otherwise the original chunk is kept. chapter_idx is 1-based.
    """
    from . import blackbox
    bb = blackbox.current()
    if not chapter_text or _wc(chapter_text) < 80:
        return chapter_text
    ratio = float(load_settings().get("polish_min_ratio", 0.95) or 0.95)
    system = (
        "You are a careful line editor for fiction. Improve flow, grammar, and natural voice "
        "sentence by sentence. Keep every event, line of dialogue, detail and character name. "
        "Do not summarise, do not cut, do not add new scenes, do not change the ending. "
        "Return the full revised passage only, about the same length as the original."
    )
    pieces = _chunks(chapter_text)
    out = []
    for k, piece in enumerate(pieces, 1):
        try:
            revised, _, meta = call_meta(
                system,
                f"Passage {k}/{len(pieces)} of Chapter {chapter_idx} of '{spec.get('title')}' "
                f"(narrator: {spec.get('narrator')}):\n\n{piece}",
                max_tokens=int(_wc(piece) * 1.7) + 300, temperature=0.5,
                stage=f"polish:ch{chapter_idx}")
            revised = _strip_heading(revised)
            ok = (_wc(revised) >= _wc(piece) * ratio and not meta.get("truncated")
                  and _ends_cleanly(revised))
        except Exception as e:
            if bb:
                bb.error(f"polish chapter {chapter_idx} chunk {k}", e)
            revised, ok, meta = piece, False, {}
        if bb:
            bb.metric(chapter=chapter_idx, stage=f"polish-chunk{k}", backend=meta.get("backend"),
                      model=meta.get("model"), seconds=meta.get("seconds"),
                      completion_tokens=meta.get("completion_tokens"),
                      finish_reason=meta.get("finish_reason"), words_before=_wc(piece),
                      words_after=_wc(revised), net_change=_wc(revised) - _wc(piece),
                      accepted=ok, truncated=meta.get("truncated"),
                      note="" if ok else "rejected: shorter/truncated, original kept")
        out.append(revised if ok else piece)
        if k < len(pieces):
            otpm_wait(reason=f"between polish chunks ch{chapter_idx}")
    result = "\n\n".join(out)
    if bb:
        bb.revision(chapter_idx, "polish", chapter_text, result, accepted=True)
    return result


def continuity_edit(spec: dict, summaries: list[str], outline_lines: list[str]) -> str:
    """Whole-book continuity pass over summaries. Returns editor notes (not full rewrite)."""
    system = (
        "You are a continuity editor. List only concrete problems: name slips, timeline gaps, "
        "contradictions (numbers, locations, who is alive, technology), outline beats that "
        "did not happen, characters who vanish. If the book is coherent, say 'No major issues.' "
        "Be brief. Bullet points only."
    )
    body = "\n".join(
        f"Ch{i+1} (planned: {outline_lines[i] if i < len(outline_lines) else ''}): {s}"
        for i, s in enumerate(summaries)
    )
    user = (
        f"Book: {spec.get('title')} ({spec.get('genre')})\n"
        f"Cast: {', '.join(c.get('name','') for c in (spec.get('characters') or []))}\n\n"
        f"{body[:9000]}"
    )
    try:
        notes, _, _ = call_meta(system, user, max_tokens=900, temperature=0.3, stage="continuity")
        return notes.strip()
    except Exception as e:
        return f"(continuity pass skipped: {e})"


def assemble_book(spec, chapters: list[tuple[str, str]]) -> str:
    parts = [f"# {spec.title}", "", f"*by {spec.narrator}*", "", "## Contents", ""]
    for i, _ in enumerate(chapters, 1):
        parts.append(f"- Chapter {i}")
    parts += ["", "## A Note Before You Begin", "",
              "This book is original work. Its people, places, and events are inventions; "
              "any resemblance to real persons or events is coincidence."]
    for i, (_, body) in enumerate(chapters, 1):
        parts += ["", f"### Chapter {i}", "", body.strip()]
    parts += ["", "---", "", "## About the Author", "",
              "Slife Strife is committed to pursuing the highest standards of book development. "
              "Quality takes priority over quantity. Every publication is developed with careful "
              "attention to originality, storytelling, presentation, and the reader's experience."]
    return "\n".join(parts) + "\n"


def _book_words(chapters) -> int:
    return sum(_wc(b) for _, b in chapters)


def generate_book_llm(spec_dict: dict, cache_dir, expand: bool | None = None) -> tuple:
    """Full pipeline with Production Black Box logging.

    outline → chapters (segmented write to target → length-guarded polish) → summaries →
    continuity notes → whole-book length gate → status.

    Existing chapter files are never overwritten unless settings['extend_existing'] is
    True, in which case the untouched original is first copied to originals/.
    Sets spec.generation_status to 'complete' or 'completed with deficiencies'.
    """
    from .models import BookSpec
    from . import blackbox

    s = load_settings()
    if expand is None:
        expand = bool(s.get("expand_chapters", True))
    do_polish = bool(s.get("do_polish", True))
    do_continuity = bool(s.get("do_continuity", True))
    qc_floor = int(s.get("qc_floor") or s.get("words_per_book_min") or 20000)
    target_ch = int(s.get("chapter_target_words", 1200) or 1200)
    extend_existing = bool(s.get("extend_existing", False))
    gate_rounds = int(s.get("max_gate_rounds", 4) or 4)

    cache = Path(cache_dir)
    cache.mkdir(parents=True, exist_ok=True)
    keys = ("title", "genre", "niche", "narrator", "voice_profile", "characters", "structure", "visual_style")
    kwargs = {k: spec_dict[k] for k in keys if k in spec_dict}
    kwargs.setdefault("voice_profile", {})
    kwargs.setdefault("characters", [])
    kwargs.setdefault("structure", "")
    kwargs.setdefault("visual_style", "")
    spec = BookSpec(**kwargs)

    bb = blackbox.start(cache, spec.title, snapshots=bool(s.get("diagnostic_snapshots", True)))
    reset_run_counter()
    bb.event("settings", chapter_target_words=target_ch, qc_floor=qc_floor,
             segment_words=_segment_settings()[0], segment_max_tokens=_segment_settings()[1],
             otpm_wait_seconds=s.get("otpm_wait_seconds"), chain=configured_backends(),
             do_polish=do_polish, do_continuity=do_continuity, extend_existing=extend_existing)

    try:
        return _generate(spec, spec_dict, cache, bb, s, do_polish, do_continuity, qc_floor,
                         target_ch, extend_existing, gate_rounds)
    except Exception as e:
        bb.error("generate_book_llm", e)
        raise
    finally:
        blackbox.stop()


def _generate(spec, spec_dict, cache, bb, s, do_polish, do_continuity, qc_floor, target_ch,
              extend_existing, gate_rounds):
    prompt_spec = spec.to_dict()
    for extra_k in ("premise", "originality_hook", "unique_elements", "tropes", "reference_signals"):
        if extra_k in spec_dict:
            prompt_spec[extra_k] = spec_dict[extra_k]

    bb.context = {"stage": "originality"}
    orig_file = cache / "originality.json"
    if orig_file.exists():
        try:
            orig = json.loads(orig_file.read_text(encoding="utf-8"))
        except Exception:
            orig = {}
    else:
        orig = originality_brief(prompt_spec)
        _atomic_write(orig_file, json.dumps(orig, indent=1))
        otpm_wait(reason="after originality brief")
    if orig:
        prompt_spec["premise"] = orig.get("premise") or prompt_spec.get("premise") or ""
        prompt_spec["originality_hook"] = orig.get("originality_hook") or ""
        prompt_spec["unique_elements"] = orig.get("unique_elements") or []
        prompt_spec["tropes"] = orig.get("tropes_to_avoid") or orig.get("tropes") or []
        try:
            from .bible import register_originality
            register_originality(prompt_spec)
        except Exception:
            pass

    bb.context = {"stage": "outline"}
    outline_file = cache / "outline.json"
    if outline_file.exists():
        ol = json.loads(outline_file.read_text(encoding="utf-8"))
    else:
        ol = outline(prompt_spec)
        _atomic_write(outline_file, json.dumps(ol, indent=1))
        otpm_wait(reason="after outline")
    bb.event("outline_ready", chapters=len(ol))

    try:
        from .bible import bible_card_for_prompt, ingest_chapter_facts
        bible_summary = bible_card_for_prompt(spec.to_dict())
    except Exception:
        bible_summary = f"Genre {spec.genre}; niche {spec.niche}."
        ingest_chapter_facts = None

    chapters, summaries = [], []
    for i, beat in enumerate(ol):
        bb.context = {"chapter": i + 1}
        f = cache / f"chapter_{i + 1:02d}.md"
        prev = summaries[-1] if summaries else ""
        if f.exists() and f.stat().st_size > 200:
            body = f.read_text(encoding="utf-8")
            bb.event("chapter_reused", words=_wc(body))
            if extend_existing and _wc(body) < target_ch * 0.9:
                orig_dir = cache / "originals"
                orig_dir.mkdir(exist_ok=True)
                if not (orig_dir / f.name).exists():
                    (orig_dir / f.name).write_text(body, encoding="utf-8")
                start_words = _wc(body)
                body = trim_to_last_sentence(body)
                body = grow_chapter(prompt_spec, i, beat, body, target_ch, prev, bible_summary,
                                    stage="extend")
                if _wc(body) >= start_words:
                    _atomic_write(f, body)
                bb.event("chapter_extended", words_before=start_words, words_after=_wc(body))
        else:
            body = grow_chapter(prompt_spec, i, beat, "", target_ch, prev, bible_summary)
            _atomic_write(f, body)  # checkpoint the draft before polishing
            bb.event("checkpoint", file=f.name, words=_wc(body), step="draft")
            otpm_wait(reason="after draft")
            if do_polish:
                polished = polish_chapter(prompt_spec, body, i + 1)
                if _wc(polished) >= _wc(body) * 0.95:
                    body = polished
                _atomic_write(f, body)
                bb.event("checkpoint", file=f.name, words=_wc(body), step="polish")
                otpm_wait(reason="after polish")
        chapters.append((beat, body))

        sf = cache / f"summary_{i + 1:02d}.txt"
        if sf.exists() and not (extend_existing and (cache / "originals" / f.name).exists()
                                and sf.stat().st_mtime < f.stat().st_mtime):
            summaries.append(sf.read_text(encoding="utf-8"))
        else:
            try:
                sm = summarize(prompt_spec, i, body)
            except Exception as e:
                bb.error(f"summary ch{i + 1}", e)
                sm = body[:200].replace("\n", " ") + "…"
            _atomic_write(sf, sm)
            summaries.append(sm)
            if ingest_chapter_facts:
                try:
                    ingest_chapter_facts(spec.title, sm)
                except Exception:
                    pass
            otpm_wait(reason="after summary")

    bb.context = {"stage": "continuity"}
    notes_file = cache / "continuity_notes.txt"
    if notes_file.exists() and not extend_existing:
        continuity_notes = notes_file.read_text(encoding="utf-8")
    elif do_continuity:
        continuity_notes = continuity_edit(spec.to_dict(), summaries, ol)
        _atomic_write(notes_file, continuity_notes)
    else:
        continuity_notes = "(continuity pass disabled by effort settings)"
        _atomic_write(notes_file, continuity_notes)

    # Whole-book length gate: loops on word count, bounded by rounds and lack of progress
    bb.context = {"stage": "length_gate"}
    rounds = 0
    while _book_words(chapters) < qc_floor and rounds < gate_rounds:
        rounds += 1
        before = _book_words(chapters)
        deficit = qc_floor - before
        order = sorted(range(len(chapters)), key=lambda k: _wc(chapters[k][1]))
        for k in order[: max(3, len(chapters) // 3)]:
            beat, body = chapters[k]
            tgt = max(target_ch, _wc(body) + min(1200, deficit // max(1, len(chapters) // 3) + 200))
            new = expand_chapter(prompt_spec, body, k + 1, beat, target_words=tgt)
            if _wc(new) > _wc(body):
                chapters[k] = (beat, new)
                _atomic_write(cache / f"chapter_{k + 1:02d}.md", new)
            otpm_wait(reason="length gate")
        gained = _book_words(chapters) - before
        bb.event("length_gate_round", round=rounds, words_before=before,
                 words_after=_book_words(chapters), gained=gained)
        if gained < max(200, before * 0.01):
            bb.event("length_gate_stalled", round=rounds)
            break

    text = humanize(assemble_book(spec, chapters))
    spec.word_count = len(text.split())
    spec.chapter_summaries = summaries

    rows, problems = [], []
    for k, (_, body) in enumerate(chapters, 1):
        clean = _ends_cleanly(body)
        note = ""
        if _wc(body) < target_ch * 0.8:
            note = "short"
            problems.append(f"Chapter {k} is {_wc(body)} words (target {target_ch}).")
        if not clean:
            note = (note + ", " if note else "") + "ends mid-sentence"
            problems.append(f"Chapter {k} ends mid-sentence.")
        rows.append({"chapter": k, "words": _wc(body), "target": target_ch,
                     "ends_cleanly": clean, "note": note})
    total = _book_words(chapters)
    if total < qc_floor:
        problems.insert(0, f"Book is {total:,} words; minimum for this run was {qc_floor:,}.")
    status = "complete" if not problems else "completed with deficiencies"
    spec.generation_status = status
    spec.generation_problems = problems
    bb.write_report(status, int(s.get("target_words") or qc_floor), rows, problems,
                    extra="## Continuity notes\n\n" + continuity_notes)
    _atomic_write(cache / "status.json", json.dumps(
        {"status": status, "words": total, "qc_floor": qc_floor, "problems": problems}, indent=1))

    _atomic_write(cache / "full.md", text)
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

    # NOTE: random TEXTURE-sentence injection removed: it inserted lines unrelated
    # to the scene (e.g. 'He didn't answer right away.' with no 'he' present).
    return out.strip() + "\n"


def rewrite_chapter_with_llm(spec: dict, chapter_text: str, chapter_idx: int) -> str:
    if not available() or load_settings().get("llm_backend") == "template":
        return humanize(chapter_text, voice=spec.get("voice_profile"))
    return humanize(
        polish_chapter(spec, chapter_text, chapter_idx),
        voice=spec.get("voice_profile"),
    )
