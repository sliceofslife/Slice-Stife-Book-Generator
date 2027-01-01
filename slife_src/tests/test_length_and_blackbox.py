"""Offline tests: no network, no real API keys. Run: python -m pytest tests -q"""
import json
import re
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from slife_engine import llm, blackbox, qc, effort  # noqa: E402

WORDS = ("tide lamp brass gear fog stone rope salt keeper lens hum night bell wave "
         "harbor ledger oil wick glass tower").split()


class FakeModel:
    """Pretends to be a provider. Respects max_tokens (~0.75 words/token) and truncates
    mid-sentence when it runs out, exactly like the real failure."""

    def __init__(self, polish_ratio=1.0):
        self.calls = []
        self.polish_ratio = polish_ratio
        self.n = 0

    def _prose(self, words):
        out, sent = [], []
        for k in range(words):
            self.n += 1
            sent.append(WORDS[self.n % len(WORDS)])
            if len(sent) >= 12:
                out.append(" ".join(sent).capitalize() + ".")
                sent = []
        if sent:
            out.append(" ".join(sent).capitalize() + ".")
        return " ".join(out)

    def create(self, model, temperature, messages, max_tokens):
        user = messages[1]["content"]
        self.calls.append({"max_tokens": max_tokens, "user": user[:200]})
        cap = int(max_tokens * 0.75)
        if "Passage" in user and "Chapter" in user:  # polish
            body = user.split(":\n\n", 1)[1]
            n = int(len(body.split()) * self.polish_ratio)
            text, finish = " ".join(body.split()[:n]), "stop"
            if not text.endswith("."):
                text += "."
        elif "Summarize" in messages[0]["content"]:
            text, finish = "Maren climbs the tower. She finds the tape.", "stop"
        elif "continuity editor" in messages[0]["content"]:
            text, finish = "No major issues.", "stop"
        else:
            m = re.search(r"~(\d+)", user)
            want = int(m.group(1)) if m else 1200
            if want > cap:
                text = self._prose(cap) + " and then she"  # cut off mid-sentence
                finish = "length"
            else:
                text, finish = self._prose(want), "stop"
        choice = types.SimpleNamespace(message=types.SimpleNamespace(content=text), finish_reason=finish)
        usage = types.SimpleNamespace(prompt_tokens=len(user) // 4, completion_tokens=int(len(text.split()) * 1.33))
        return types.SimpleNamespace(choices=[choice], usage=usage)


@pytest.fixture
def env(tmp_path, monkeypatch):
    settings = {
        "llm_backend": "groq", "llm_fallbacks": [], "groq_api_key": "gsk_FAKEKEYFORTESTS123456",
        "chapter_target_words": 2000, "segment_words": 900, "chapter_max_tokens": 0,
        "qc_floor": 7000, "target_words": 8000, "otpm_wait_seconds": 0,
        "max_model_calls": 400, "do_polish": True, "do_continuity": True,
        "words_per_book_min": 7000, "words_per_book_max": 20000, "chapters_per_book": 4,
        "max_gate_rounds": 3, "polish_min_ratio": 0.95, "diagnostic_snapshots": True,
    }
    fake = FakeModel()
    monkeypatch.setattr(llm, "load_settings", lambda: dict(settings))
    monkeypatch.setattr(llm, "TRACK", tmp_path / "usage.json")
    monkeypatch.setattr(llm, "_client", lambda b: types.SimpleNamespace(
        chat=types.SimpleNamespace(completions=fake)))
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)
    monkeypatch.setattr(llm, "_model_for", lambda b: "fake-model")
    monkeypatch.setattr(qc, "load_settings", lambda: dict(settings))
    return types.SimpleNamespace(settings=settings, fake=fake, tmp=tmp_path)


SPEC = {"title": "Test Book", "genre": "Mystery", "niche": "lighthouse", "narrator": "Maren",
        "voice_profile": {}, "characters": [{"name": "Maren", "role": "keeper"}],
        "structure": "", "visual_style": ""}


def test_chapter_reaches_target_despite_small_calls(env):
    text = llm.chapter(SPEC, 0, "Maren climbs the tower.", "", "")
    assert len(text.split()) >= 2000 * 0.9
    assert blackbox.ends_cleanly(text)
    assert all(c["max_tokens"] > 900 for c in env.fake.calls)


def test_truncated_segments_are_trimmed_not_left_mid_sentence(env):
    env.settings["segment_words"] = 2000  # forces 'length' truncation in the fake
    env.settings["chapter_max_tokens"] = 0
    text = llm.grow_chapter(SPEC, 0, "beat", "", 1500, max_segments=3)
    assert blackbox.ends_cleanly(text)
    assert "and then she" not in text


def test_expand_appends_and_preserves_original(env):
    original = "Maren opened the door. The lamp was cold. " * 60
    out = llm.expand_chapter(SPEC, original.strip(), 1, "beat", target_words=1500)
    assert out.startswith(original.strip())
    assert len(out.split()) > len(original.split())


def test_polish_never_shortens(env):
    env.fake.polish_ratio = 0.5  # model 'polishes' by cutting half
    original = ("Maren opened the door. The lamp was cold and the oil smelled old. " * 20 + "\n\n") * 3
    out = llm.polish_chapter(SPEC, original, 1)
    assert len(out.split()) >= len(original.split())


def test_humanize_injects_no_canned_lines():
    text = ("word " * 150 + "\n\n") * 40
    out = llm.humanize(text)
    for line in llm.TEXTURE:
        assert line not in out


def test_full_run_logs_black_box_and_status(env):
    book = env.tmp / "book"
    (book).mkdir()
    (book / "outline.json").write_text(json.dumps(["one", "two", "three", "four"]))
    (book / "originality.json").write_text("{}")
    spec, text = llm.generate_book_llm(SPEC, book)
    d = book / "diagnostics"
    for name in ("production_log.jsonl", "chapter_metrics.csv", "revision_history.json",
                 "generation_report.md"):
        assert (d / name).exists(), name
    assert spec.generation_status in ("complete", "completed with deficiencies")
    assert len(text.split()) >= 7000
    assert json.loads((book / "status.json").read_text())["words"] >= 7000
    everything = "".join(p.read_text(encoding="utf-8", errors="ignore")
                         for p in d.rglob("*") if p.is_file())
    assert "gsk_FAKEKEY" not in everything
    assert "### Chapter 1\n" in text  # heading is not the full outline sentence


def test_short_run_is_flagged_not_declared_complete(env):
    env.settings["chapter_target_words"] = 400
    env.settings["qc_floor"] = 50000
    env.settings["max_gate_rounds"] = 1
    book = env.tmp / "short"
    book.mkdir()
    (book / "outline.json").write_text(json.dumps(["one", "two"]))
    (book / "originality.json").write_text("{}")
    spec, text = llm.generate_book_llm(SPEC, book)
    assert spec.generation_status == "completed with deficiencies"
    assert "minimum" in (book / "diagnostics" / "generation_report.md").read_text()


def test_existing_chapters_not_overwritten_by_default(env):
    book = env.tmp / "keep"
    book.mkdir()
    (book / "outline.json").write_text(json.dumps(["one"]))
    (book / "originality.json").write_text("{}")
    orig = "Existing chapter text that must survive. " * 20
    (book / "chapter_01.md").write_text(orig)
    env.settings["qc_floor"] = 10
    llm.generate_book_llm(SPEC, book)
    assert (book / "chapter_01.md").read_text() == orig


def test_extend_existing_backs_up_original(env):
    env.settings["extend_existing"] = True
    env.settings["qc_floor"] = 10
    book = env.tmp / "ext"
    book.mkdir()
    (book / "outline.json").write_text(json.dumps(["one"]))
    (book / "originality.json").write_text("{}")
    orig = "Existing chapter text that must survive. " * 20 + "And then the hum didn"
    (book / "chapter_01.md").write_text(orig)
    llm.generate_book_llm(SPEC, book)
    assert (book / "originals" / "chapter_01.md").read_text() == orig
    new = (book / "chapter_01.md").read_text()
    assert new.startswith("Existing chapter text that must survive.")
    assert len(new.split()) > len(orig.split())
    assert blackbox.ends_cleanly(new)


def test_redaction():
    assert "gsk_" not in blackbox.redact("key gsk_abcdefghijklmnop")
    assert blackbox.redact({"api_key": "x", "n": 1}) == {"api_key": "[REDACTED]", "n": 1}
    assert "Bearer" not in blackbox.redact("Authorization: Bearer abcdefghijkl")


def test_qc_flags_truncated_chapters_in_real_manuscript(monkeypatch):
    full = ROOT / "data" / "chapters" / "island_working_life" / "full.md"
    if not full.exists():
        pytest.skip("manuscript not present")
    monkeypatch.setattr(qc, "load_settings", lambda: {"words_per_book_min": 40375, "words_per_book_max": 60000})
    r = qc.check(full.read_text(encoding="utf-8"), types.SimpleNamespace(characters=[]))
    truncated = [i for i in r["issues"] if i.startswith("TRUNCATED")]
    assert len(truncated) >= 10
    assert any(i.startswith("FILLER") for i in r["issues"])


def test_effort_token_budget_not_capped_at_900(monkeypatch):
    monkeypatch.setattr(effort, "load_settings", lambda: {"segment_words": 900, "otpm_wait_seconds": 70, "pacing": "fixed",
                                                          "llm_backend": "groq"})
    r = effort.resolve(2, 2, 2, 2, genre="Mystery & Thriller")
    assert r["max_tokens"] > 900
    est = effort.estimate_minutes(r, ["groq"])
    assert "70s" in est["summary"]
    monkeypatch.setattr(effort, "load_settings", lambda: {"segment_words": 900, "otpm_wait_seconds": 0, "pacing": "fixed",
                                                          "llm_backend": "groq"})
    assert effort.estimate_minutes(r, ["groq"])["minutes"] < est["minutes"]


def test_reasoning_blocks_stripped():
    assert llm._strip_reasoning("<think>plan plan</think>Real prose.") == "Real prose."


def test_rate_headers_parsed_and_used(monkeypatch):
    llm._RATE.clear()
    llm._record_rate_headers("groq", {
        "x-ratelimit-remaining-tokens": "500", "x-ratelimit-reset-tokens": "7.66s",
        "x-ratelimit-remaining-requests": "42", "x-ratelimit-limit-requests": "100",
        "x-ratelimit-reset-requests": "2m59.56s"})
    info = llm._RATE["groq"]
    assert info["tpm_remaining"] == 500 and abs(info["tpm_reset_s"] - 7.66) < 1e-6
    assert abs(info["day_requests_reset_s"] - 179.56) < 1e-6
    wait, why = llm.smart_wait_seconds("groq", 3000)
    assert 7 < wait < 9 and "token window" in why
    llm._RATE["groq"]["tpm_remaining"] = 7000
    llm._RATE["groq"]["last_call_end"] = 0
    assert llm.smart_wait_seconds("groq", 3000)[0] == 0.0


def test_auto_pacing_does_not_sleep_70s(env):
    env.settings["pacing"] = "auto"
    slept = []
    monkeypatch_sleep = lambda s: slept.append(s)
    llm.time.sleep = monkeypatch_sleep
    llm.chapter(SPEC, 0, "beat", "", "")
    assert all(s < 70 for s in slept)


def test_daily_capacity_warning(env):
    llm._RATE.clear()
    llm._RATE["groq"] = {"day_requests_remaining": 30}
    w = llm.check_daily_capacity(120)
    assert any("30 requests left" in x for x in w)
    llm._RATE.clear()
