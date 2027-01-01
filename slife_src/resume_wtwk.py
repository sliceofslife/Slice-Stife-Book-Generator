#!/usr/bin/env python3
"""Resume What the Water Keeps from first missing chapter. Paced for Groq OTPM=1000."""
import time, json, sys, traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from slife_engine.config import DATA, OUT
from slife_engine import manuscript, bible, llm, qc, illustrations, export
from slife_engine import llm as L

LOG = Path("/tmp/slife_resume_log.txt")

def log(msg):
    line = msg if msg.endswith("\n") else msg + "\n"
    sys.stdout.write(line)
    sys.stdout.flush()
    try:
        with LOG.open("a", encoding="utf-8") as f:
            f.write(line)
    except OSError:
        pass

def main():
    cache_dir = DATA / "chapters" / "what_the_water_keeps"
    cache_dir.mkdir(parents=True, exist_ok=True)
    ol = json.loads((cache_dir / "outline.json").read_text(encoding="utf-8"))
    log(f"Resuming What the Water Keeps, {len(ol)} beats")

    spec, _ = manuscript.build_book("Mystery & Thriller", "Harbor-town blackmail mystery")
    spec.title = "What the Water Keeps"
    spec_dict = spec.to_dict()
    spec_dict["title"] = "What the Water Keeps"
    bible_summary = (
        "Genre Mystery & Thriller; niche Harbor-town blackmail mystery; "
        "characters Maren, Tomas, Ingrid, Cole, Erik, Anouk."
    )

    chapters, summaries = [], []
    for i, beat in enumerate(ol):
        cf = cache_dir / f"chapter_{i+1:02d}.md"
        sf = cache_dir / f"summary_{i+1:02d}.txt"
        if cf.exists() and cf.stat().st_size > 200:
            body = cf.read_text(encoding="utf-8")
            log(f"  Ch {i+1:02d} cached ({len(body.split())} words)")
        else:
            log(f"  Ch {i+1:02d} writing: {beat[:70]}…")
            try:
                body = L.chapter(spec_dict, i, beat, summaries[-1] if summaries else "", bible_summary)
            except Exception as e:
                log(f"      CHAPTER FAIL: {e}")
                log(traceback.format_exc())
                # wait and retry once
                time.sleep(90)
                body = L.chapter(spec_dict, i, beat, summaries[-1] if summaries else "", bible_summary)
            log(f"      draft {len(body.split())}w — OTPM wait 75s…")
            time.sleep(75)
            log("      polishing…")
            try:
                body = L.polish_chapter(spec_dict, body, i + 1)
            except Exception as e:
                log(f"      polish skipped: {e}")
            cf.write_text(body, encoding="utf-8")
            log(f"      saved {len(body.split())} words")
            time.sleep(75)
        chapters.append((beat, body))
        if sf.exists():
            summaries.append(sf.read_text(encoding="utf-8"))
        else:
            try:
                s = L.summarize(spec_dict, i, body)
            except Exception:
                s = body[:180].replace("\n", " ") + "…"
            sf.write_text(s, encoding="utf-8")
            summaries.append(s)
            time.sleep(10)

    parts = [f"# {spec.title}\n", f"*by {spec.narrator}*\n", "## Contents\n"]
    for i, (beat, _) in enumerate(chapters, 1):
        parts.append(f"- Chapter {i}: {beat}")
    parts.append(
        "\n## A Note Before You Begin\n\n"
        "This book is original work. Its people, places, and events are inventions.\n"
    )
    for i, (beat, body) in enumerate(chapters, 1):
        parts.append(f"\n### Chapter {i}: {beat}\n\n{body}\n")
    parts.append(
        "\n---\n\n## About the Author\n\n"
        "Slife Strife is committed to pursuing the highest standards of book development.\n"
    )
    text = "\n".join(parts)
    text = L.humanize(text, voice=spec.voice_profile if isinstance(spec.voice_profile, dict) else {})
    spec.word_count = len(text.split())
    (cache_dir / "full.md").write_text(text, encoding="utf-8")
    log(f"FULL MANUSCRIPT: {spec.word_count} words")

    bible.add_book(spec.to_dict())
    bible.update_status(spec.title, "draft")
    r = qc.check(text, spec)
    log(f"QC: {'PASS' if r['passed'] else r['issues']} words={r.get('word_count')}")
    qc.report({spec.title: r}, OUT / "qa_report.md")

    out_dir = OUT / "what_the_water_keeps"
    illus, cover = illustrations.generate(spec, out_dir / "illustrations")
    files = export.export_all(spec, text, cover, illus, out_dir)
    log(f"Export: {export.validate(files)}")
    log(f"DONE {spec.title}")
    log(f"DIR {out_dir}")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        log("FATAL:\n" + traceback.format_exc())
        raise
