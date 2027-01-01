#!/usr/bin/env python3
"""Lengthen an existing manuscript WITHOUT touching the original.

    python continue_manuscript.py island_working_life --trial 2
        Copy the book to data/chapters/island_working_life_extended/ and extend only
        chapters 1-2, so you can read the result before spending a full run.

    python continue_manuscript.py island_working_life
        Extend every short chapter in the copy, re-summarise, run the length gate,
        write full.md and the diagnostics report.

The original folder is never written to. In the copy, each chapter's pre-extension
text is kept in originals/ and every pass is snapshotted in diagnostics/snapshots/.
Existing text is kept word-for-word; new prose is appended after the last complete
sentence (a chapter that stopped mid-sentence loses only that unfinished fragment).
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from slife_engine.config import DATA, OUT, load_settings  # noqa: E402
from slife_engine import llm, qc, blackbox  # noqa: E402


def _spec_for(book_dir: Path, title_guess: str) -> dict:
    try:
        b = json.loads((DATA / "book_bible.json").read_text(encoding="utf-8"))
        for x in b.get("books", []):
            if x.get("title", "").lower().replace(" ", "_") == title_guess:
                return dict(x)
    except Exception:
        pass
    return {"title": title_guess.replace("_", " ").title(), "genre": "", "niche": "",
            "narrator": "", "voice_profile": {}, "characters": [], "structure": "", "visual_style": ""}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("book", help="folder name under data/chapters, e.g. island_working_life")
    ap.add_argument("--trial", type=int, default=0, help="extend only the first N chapters")
    ap.add_argument("--suffix", default="_extended")
    args = ap.parse_args()

    src = DATA / "chapters" / args.book
    if not src.exists():
        sys.exit(f"Not found: {src}")
    dst = DATA / "chapters" / (args.book + args.suffix)
    if not dst.exists():
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns("diagnostics"))
        print(f"Copied original to {dst} (original untouched)")
    else:
        print(f"Continuing in existing copy {dst}")

    spec = _spec_for(src, args.book)
    real_settings = llm.load_settings

    def patched():
        s = real_settings()
        s["extend_existing"] = True
        return s

    llm.load_settings = patched  # only this process; settings.json is not modified
    s = patched()
    target = int(s.get("chapter_target_words", 1200) or 1200)
    print(f"Chapter target: {target} words · book minimum: {s.get('qc_floor')} words")

    if args.trial:
        ol = json.loads((dst / "outline.json").read_text(encoding="utf-8"))
        bb = blackbox.start(dst, spec.get("title", args.book) + " (trial)")
        llm.reset_run_counter()
        rows = []
        try:
            for i in range(min(args.trial, len(ol))):
                f = dst / f"chapter_{i + 1:02d}.md"
                body = f.read_text(encoding="utf-8")
                (dst / "originals").mkdir(exist_ok=True)
                if not (dst / "originals" / f.name).exists():
                    shutil.copy2(f, dst / "originals" / f.name)
                prev = ""
                if i > 0 and (dst / f"summary_{i:02d}.txt").exists():
                    prev = (dst / f"summary_{i:02d}.txt").read_text(encoding="utf-8")
                before = len(body.split())
                print(f"Chapter {i + 1}: {before} words → extending…", flush=True)
                new = llm.grow_chapter(spec, i, ol[i], llm.trim_to_last_sentence(body), target,
                                       prev, "", stage="extend")
                if len(new.split()) >= before:
                    f.write_text(new, encoding="utf-8")
                rows.append({"chapter": i + 1, "words": len(new.split()), "target": target,
                             "ends_cleanly": blackbox.ends_cleanly(new)})
                print(f"   now {len(new.split())} words")
            rep = bb.write_report("trial", target * len(rows), rows)
            print(f"Trial done. Report: {rep}")
        finally:
            blackbox.stop()
        return

    spec_out, text = llm.generate_book_llm(spec, dst)
    r = qc.check(text, spec_out)
    qc.report({spec_out.title: r}, OUT / "qa_report.md", also_to=dst)
    print(f"Status: {getattr(spec_out, 'generation_status', '?')} · {spec_out.word_count} words")
    print(f"Report: {dst / 'diagnostics' / 'generation_report.md'}")


if __name__ == "__main__":
    main()
