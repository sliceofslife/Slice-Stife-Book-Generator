"""Production Black Box: a per-book audit trail of what the engine actually did.

Writes into <book folder>/diagnostics/:
  production_log.jsonl   one JSON event per line (append-only)
  chapter_metrics.csv    one row per chapter step (target vs actual words, tokens, etc.)
  revision_history.json  before/after word counts for every pass that changed text
  errors.log             failures, retries, fallbacks
  snapshots/             optional text of each chapter after each pass (for diffs)
  generation_report.md   human-readable summary (written by write_report)

Never records API keys, authorization headers, or model reasoning. Prompts are
not logged; only their size.
"""
from __future__ import annotations

import csv
import json
import re
import threading
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

_SECRET_PATTERNS = [
    re.compile(r"(sk-or-[A-Za-z0-9_\-]{6,})"),
    re.compile(r"(sk-[A-Za-z0-9_\-]{12,})"),
    re.compile(r"(gsk_[A-Za-z0-9_\-]{6,})"),
    re.compile(r"(Bearer\s+[A-Za-z0-9._\-]{8,})", re.I),
    re.compile(r"(AIza[0-9A-Za-z_\-]{20,})"),
]
_SECRET_KEYS = {"api_key", "authorization", "headers", "key", "token", "password", "secret"}

_lock = threading.RLock()
_current: "BlackBox | None" = None


def redact(value):
    """Remove anything that looks like a credential, recursively."""
    if isinstance(value, str):
        out = value
        for p in _SECRET_PATTERNS:
            out = p.sub("[REDACTED]", out)
        return out
    if isinstance(value, dict):
        return {
            k: ("[REDACTED]" if str(k).lower() in _SECRET_KEYS else redact(v))
            for k, v in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [redact(v) for v in value]
    return value


def word_count(text: str | None) -> int:
    return len((text or "").split())


def ends_cleanly(text: str | None) -> bool:
    """True if text ends on sentence punctuation (optionally followed by a closing quote)."""
    t = (text or "").rstrip()
    if not t:
        return False
    t = t.rstrip("\"'\u201d\u2019)*_ ")
    return bool(t) and t[-1] in ".?!\u2026"


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


METRIC_FIELDS = [
    "time", "chapter", "stage", "backend", "model", "seconds", "prompt_tokens",
    "completion_tokens", "finish_reason", "target_words", "words_before",
    "words_after", "net_change", "accepted", "truncated", "ends_cleanly", "note",
]


class BlackBox:
    def __init__(self, book_dir, title: str = "", snapshots: bool = True):
        self.book_dir = Path(book_dir)
        self.dir = self.book_dir / "diagnostics"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.title = title
        self.snapshots = snapshots
        self.run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.started = time.monotonic()
        self.calls = 0
        self.failed_calls = 0
        self.wait_seconds = 0.0
        self.context: dict = {}
        self.event("run_start", title=title)

    # ----------------------------------------------------------- core writers
    def event(self, kind: str, **data):
        rec = {"time": _now(), "run": self.run_id, "event": kind, **self.context, **data}
        rec = redact(rec)
        with _lock:
            with (self.dir / "production_log.jsonl").open("a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")

    def error(self, where: str, exc: BaseException | str, **data):
        msg = exc if isinstance(exc, str) else f"{type(exc).__name__}: {exc}"
        self.event("error", where=where, message=str(msg)[:500], **data)
        with _lock:
            with (self.dir / "errors.log").open("a", encoding="utf-8") as f:
                f.write(redact(f"[{_now()}] {where}: {msg}\n"))
                if not isinstance(exc, str):
                    tb = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
                    f.write(redact(tb) + "\n")

    def metric(self, **row):
        row = {k: row.get(k, "") for k in METRIC_FIELDS} | {"time": _now()}
        path = self.dir / "chapter_metrics.csv"
        with _lock:
            new = not path.exists()
            with path.open("a", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, fieldnames=METRIC_FIELDS)
                if new:
                    w.writeheader()
                w.writerow(redact(row))

    def revision(self, chapter: int, stage: str, before: str, after: str, accepted: bool, note: str = ""):
        path = self.dir / "revision_history.json"
        with _lock:
            try:
                hist = json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                hist = []
            hist.append({
                "time": _now(), "run": self.run_id, "chapter": chapter, "stage": stage,
                "words_before": word_count(before), "words_after": word_count(after),
                "net_change": word_count(after) - word_count(before),
                "accepted": accepted, "note": note,
            })
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(hist, indent=1), encoding="utf-8")
            tmp.replace(path)
            if self.snapshots and after:
                sd = self.dir / "snapshots"
                sd.mkdir(exist_ok=True)
                n = len(hist)
                (sd / f"ch{chapter:02d}_{n:04d}_{stage}{'' if accepted else '_rejected'}.md").write_text(
                    after, encoding="utf-8")

    # ------------------------------------------------------------ LLM hook
    def llm_call(self, **meta):
        self.calls += 1
        if meta.get("ok") is False:
            self.failed_calls += 1
        self.event("llm_call", **meta)

    def waited(self, seconds: float, reason: str):
        self.wait_seconds += seconds
        self.event("wait", seconds=round(seconds, 1), reason=reason)

    # -------------------------------------------------------------- report
    def write_report(self, status: str, target_words: int, chapter_rows: list[dict],
                     problems: list[str] | None = None, extra: str = "") -> Path:
        elapsed = time.monotonic() - self.started
        total = sum(r.get("words", 0) for r in chapter_rows)
        lines = [
            f"# Generation report: {self.title}",
            "",
            f"- Run: {self.run_id}",
            f"- Status: **{status}**",
            f"- Words: {total:,} of target {target_words:,} "
            f"({(100 * total / target_words) if target_words else 0:.1f}%)",
            f"- Elapsed: {int(elapsed // 60)}m {int(elapsed % 60)}s "
            f"(of which waiting between calls: {int(self.wait_seconds // 60)}m {int(self.wait_seconds % 60)}s)",
            f"- Model calls: {self.calls} ({self.failed_calls} failed)",
            "",
            "## Chapters",
            "",
            "| Ch | Words | Target | % | Ends cleanly | Note |",
            "|---:|---:|---:|---:|:---:|---|",
        ]
        for r in chapter_rows:
            tgt = r.get("target", 0) or 0
            pct = f"{100 * r.get('words', 0) / tgt:.0f}%" if tgt else "-"
            lines.append(
                f"| {r.get('chapter')} | {r.get('words', 0):,} | {tgt:,} | {pct} | "
                f"{'yes' if r.get('ends_cleanly') else 'NO'} | {r.get('note', '')} |")
        if problems:
            lines += ["", "## Problems", ""] + [f"- {p}" for p in problems]
        if extra:
            lines += ["", extra]
        lines += ["", "Details: production_log.jsonl, chapter_metrics.csv, revision_history.json, errors.log."]
        path = self.dir / "generation_report.md"
        path.write_text(redact("\n".join(lines)) + "\n", encoding="utf-8")
        self.event("run_end", status=status, words=total, target=target_words,
                   elapsed_s=round(elapsed), wait_s=round(self.wait_seconds))
        return path


# ----------------------------------------------------------- module helpers
def start(book_dir, title: str = "", snapshots: bool = True) -> BlackBox:
    global _current
    _current = BlackBox(book_dir, title, snapshots)
    return _current


def current() -> "BlackBox | None":
    return _current


def stop():
    global _current
    _current = None


def export_diagnostic_report(book_dir, dest: Path | None = None) -> Path:
    """Bundle the diagnostics folder into one readable Markdown file (no secrets)."""
    d = Path(book_dir) / "diagnostics"
    if not d.exists():
        raise FileNotFoundError(f"No diagnostics for {book_dir}")
    parts = [f"# Diagnostic report: {Path(book_dir).name}", f"Exported {_now()}", ""]
    for name in ("generation_report.md", "quality_report.md", "chapter_metrics.csv",
                 "revision_history.json", "errors.log"):
        p = d / name
        if p.exists():
            body = p.read_text(encoding="utf-8", errors="replace")
            parts += [f"## {name}", "", "```", body[-60000:], "```", ""]
    log = d / "production_log.jsonl"
    if log.exists():
        tail = log.read_text(encoding="utf-8", errors="replace").splitlines()[-400:]
        parts += ["## production_log.jsonl (last 400 events)", "", "```", *tail, "```"]
    dest = Path(dest) if dest else d / f"diagnostic_report_{datetime.now():%Y%m%d_%H%M%S}.md"
    dest.write_text(redact("\n".join(parts)), encoding="utf-8")
    return dest
