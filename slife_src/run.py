"""Headless pipeline: research → generate (1 book by default) → QC → illustrate → export → KDP pack."""
import argparse
from pathlib import Path
from slife_engine.config import OUT, DATA, load_settings
from slife_engine import market, manuscript, bible, illustrations, qc, export, llm, publish


def main(num_books: int = 1):
    print("1/6 Market research...")
    results, errors = market.research_all()
    counts = {k: len(v) for k, v in results.items() if isinstance(v, (list, tuple))}
    print(f"   sources={counts} status={errors}")
    niches = market.select_niches(results)
    for n in niches:
        print(f"   SELECTED: {n['genre']} — {n['name']} (demand {n['demand_score']})")
    market.research_report(results, errors, niches, OUT / "market_research_report.md")

    print("2/6 Generating manuscripts...")
    chain = llm.require_api()
    print(f"   API chain: {' → '.join(chain)}")
    print(
        f"   LLM mode: primary={chain[0]} / {load_settings().get('llm_model')} "
        f"expand={load_settings().get('expand_chapters', True)} "
        f"(budget ${load_settings()['llm_budget_usd']})"
    )
    books = []
    for n in niches[:num_books]:
        spec, _ = manuscript.build_book(n["genre"], n["name"])
        safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in spec.title.lower())
        print(f"   Writing {spec.title}…")
        spec, text = llm.generate_book_llm(spec.to_dict(), DATA / "chapters" / safe)
        full = DATA / "chapters" / safe / "full.md"
        books.append((spec, text, str(full)))
        notes = DATA / "chapters" / safe / "continuity_notes.txt"
        if notes.exists():
            print("   Continuity notes:\n" + notes.read_text()[:500])

    for spec, text, _ in books:
        ok, msg = bible.add_book(spec.to_dict())
        bible.update_status(spec.title, "draft")
        print(f"   {spec.title}: {spec.word_count} words, status="
              f"{getattr(spec, 'generation_status', '?')}, bible={msg}")

    print("3/6 Quality control...")
    results_qc = {}
    for spec, text, _ in books:
        r = qc.check(text, spec)
        results_qc[spec.title] = r
        safe_dir = DATA / "chapters" / "".join(c if c.isalnum() or c in "-_" else "_" for c in spec.title.lower())
        qc.report({spec.title: r}, OUT / "qa_report.md", also_to=safe_dir)
        print(f"   {spec.title}: {'PASS' if r['passed'] else 'ISSUES'} ({r['word_count']} words)")
        for i in r["issues"]:
            print(f"      - {i}")
    qc.report(results_qc, OUT / "qa_report.md")

    print("4/6 Illustrations + 5/6 Export + 6/6 KDP pack...")
    for spec, text, _ in books:
        safe = spec.title.lower().replace(" ", "_").replace("'", "")
        d = OUT / safe
        illus, cover = illustrations.generate(spec, d / "illustrations")
        files = export.export_all(spec, text, cover, illus, d)
        publish.write_publish_pack(
            spec, text, d, files=files, summaries=getattr(spec, "chapter_summaries", None)
        )
        print(f"   {spec.title}: {export.validate(files)} + publish pack in {d}")
    print("DONE. Output in", OUT)
    print("Bible:", bible.summary())


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Slife Strife publishing pipeline")
    ap.add_argument("-n", "--num-books", type=int, default=1, help="Books to generate (default 1)")
    args = ap.parse_args()
    main(num_books=args.num_books)
