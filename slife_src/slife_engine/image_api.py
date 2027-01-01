"""Image generation backends for covers and chapter art.

Primary → fallback chain. Never requires uploading the full manuscript —
callers pass short prompts built from an art brief.
"""
from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

from .config import load_settings, save_settings

USAGE_FILE = Path(__file__).resolve().parent.parent / "data" / "image_usage.json"


def _log_usage(backend: str, ok: bool, detail: str = ""):
    try:
        data = []
        if USAGE_FILE.exists():
            data = json.loads(USAGE_FILE.read_text(encoding="utf-8"))
        data.append({"backend": backend, "ok": ok, "detail": detail[:200], "t": time.time()})
        USAGE_FILE.parent.mkdir(parents=True, exist_ok=True)
        USAGE_FILE.write_text(json.dumps(data[-200:], indent=1), encoding="utf-8")
    except Exception:
        pass


def configured_image_backends() -> list[str]:
    s = load_settings()
    order = []
    primary = s.get("image_backend") or "pollinations"
    order.append(primary)
    for b in s.get("image_fallbacks") or ["local"]:
        if b and b not in order:
            order.append(b)
    if "local" not in order:
        order.append("local")
    return order


def require_image_backend() -> list[str]:
    """Always available: pollinations (no key) + local."""
    return configured_image_backends()


def _download(url: str, dest: Path, timeout: int = 90) -> bool:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "SlifeStrife/1.4"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            dest.write_bytes(resp.read())
        return dest.exists() and dest.stat().st_size > 1000
    except Exception as e:
        _log_usage("download", False, str(e))
        return False


def generate_pollinations(prompt: str, dest: Path, width: int = 1024, height: int = 1536) -> bool:
    """Public Pollinations endpoint — no API key."""
    q = urllib.parse.quote(prompt[:800])
    url = f"https://image.pollinations.ai/prompt/{q}?width={width}&height={height}&nologo=true&seed={int(time.time()) % 99999}"
    ok = _download(url, dest, timeout=120)
    _log_usage("pollinations", ok, prompt[:80])
    return ok


def generate_together(prompt: str, dest: Path, width: int = 1024, height: int = 1536) -> bool:
    s = load_settings()
    key = (s.get("together_api_key") or s.get("image_api_key") or "").strip()
    if not key:
        return False
    model = s.get("together_image_model") or "black-forest-labs/FLUX.1-schnell-Free"
    body = json.dumps({
        "model": model,
        "prompt": prompt[:1000],
        "width": min(width, 1440),
        "height": min(height, 1440),
        "steps": 4,
        "n": 1,
    }).encode()
    req = urllib.request.Request(
        "https://api.together.xyz/v1/images/generations",
        data=body,
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "User-Agent": "SlifeStrife/1.4",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode())
        # url or b64
        items = data.get("data") or []
        if not items:
            _log_usage("together", False, "empty data")
            return False
        item = items[0]
        if item.get("url"):
            ok = _download(item["url"], dest)
        elif item.get("b64_json"):
            import base64
            dest.write_bytes(base64.b64decode(item["b64_json"]))
            ok = dest.stat().st_size > 1000
        else:
            ok = False
        _log_usage("together", ok, prompt[:80])
        return ok
    except Exception as e:
        _log_usage("together", False, str(e))
        return False


def generate_openai_images(prompt: str, dest: Path, width: int = 1024, height: int = 1536) -> bool:
    s = load_settings()
    key = (s.get("openai_api_key") or s.get("image_api_key") or "").strip()
    if not key:
        return False
    # DALL·E 3 size options
    size = "1024x1792" if height >= width else "1792x1024"
    if abs(width - height) < 50:
        size = "1024x1024"
    body = json.dumps({
        "model": s.get("openai_image_model") or "dall-e-3",
        "prompt": prompt[:1000],
        "n": 1,
        "size": size,
        "quality": "standard",
    }).encode()
    req = urllib.request.Request(
        "https://api.openai.com/v1/images/generations",
        data=body,
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode())
        url = (data.get("data") or [{}])[0].get("url")
        if not url:
            _log_usage("openai_images", False, "no url")
            return False
        ok = _download(url, dest)
        _log_usage("openai_images", ok, prompt[:80])
        return ok
    except Exception as e:
        _log_usage("openai_images", False, str(e))
        return False


def generate_image(prompt: str, dest: Path, width: int = 1024, height: int = 1536) -> tuple[bool, str]:
    """Try backends in chain. Returns (ok, backend_used)."""
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    for backend in configured_image_backends():
        ok = False
        if backend == "pollinations":
            ok = generate_pollinations(prompt, dest, width, height)
        elif backend == "together":
            ok = generate_together(prompt, dest, width, height)
        elif backend in ("openai_images", "openai"):
            ok = generate_openai_images(prompt, dest, width, height)
        elif backend in ("local", "svg"):
            from .illustrations import make_local_cover
            ok = make_local_cover(prompt, dest, width, height)
        if ok:
            return True, backend
        time.sleep(1.5)
    return False, "none"
