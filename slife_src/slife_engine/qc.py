import re
from collections import Counter
from pathlib import Path
from .config import load_settings

AI_PHRASES = [
    "delve", "tapestry", "in today's fast-paced", "unlock the secrets",
    "game-changer", "furthermore", "moreover", "it is important to note",
    "embark on a journey", "navigate the complexities", "a myriad of",
]


def check(text, spec):
    s = load_settings()
    issues = []
    wc = len(text.split())
    if wc < s["words_per_book_min"]:
        issues.append(f"WORD COUNT: {wc} < target {s['words_per_book_min']}")
    if wc > s["words_per_book_max"] * 1.15:
        issues.append(f"WORD COUNT: {wc} > max {s['words_per_book_max']}")

    words = re.findall(r"[a-z']+", text.lower())
    top = Counter(words).most_common(12)
    stop = {
        "the", "and", "of", "to", "a", "in", "is", "it", "she", "her", "he", "his",
        "was", "that", "with", "for", "on", "as", "at", "be", "had", "not", "from",
        "by", "or", "an", "this", "they", "are", "but", "you", "all", "we", "one",
    }
    for w, c in top:
        if c > wc * 0.05 and w not in stop:
            issues.append(f"REPETITION: '{w}' x{c}")

    for p in AI_PHRASES:
        if p in text.lower():
            issues.append(f"AI-STYLE PHRASE: '{p}'")

    sents = [s for s in re.split(r"[.!?]+", text) if len(s.split()) > 3]
    if sents:
        lens = [len(s.split()) for s in sents]
        if max(lens) - min(lens) < 4:
            issues.append("READABILITY: sentence lengths too uniform")

    # Chapters that stop mid-sentence (token truncation)
    chapters = re.split(r"^#{2,3}\s*Chapter[^\n]*$", text, flags=re.M)[1:]
    for n, body in enumerate(chapters, 1):
        body = body.split("\n---\n")[0].strip()
        t = body.rstrip().rstrip("\"'\u201d\u2019)*_ ")
        if t and t[-1] not in ".?!\u2026":
            issues.append(f"TRUNCATED: chapter {n} ends mid-sentence")
    # Canned filler lines the old humaniser used to inject
    for line in ("He didn't answer right away.", "She wrote it down anyway.",
                 "The room held its breath.", "Outside, the light changed.",
                 "She let the silence sit a moment.", "That was the part no one wrote down.",
                 "It was a small thing, but it stayed with her.", "None of it felt finished."):
        if re.search(r"(^|\n)" + re.escape(line) + r"\s*(\n|$)", text):
            issues.append(f"FILLER: stand-alone canned line '{line}'")
    # Status from the generator, if it recorded one
    status = getattr(spec, "generation_status", None)
    if status and status != "complete":
        issues.append(f"GENERATION: {status}")

    if "Slife Strife" not in text:
        issues.append("AUTHOR: missing Slife Strife credit")

    for c in getattr(spec, "characters", []) or []:
        name = c.get("name") if isinstance(c, dict) else str(c)
        if name and name not in text:
            issues.append(f"CHARACTER: {name} never appears")

    return {"word_count": wc, "issues": issues, "passed": not issues}


def report(results, path, also_to=None):
    """Write the QA report; optionally copy it to a book's diagnostics/quality_report.md."""
    lines = ["# Quality Assurance Report", ""]
    for title, r in results.items():
        lines.append(f"## {title}: {'PASS' if r['passed'] else 'ISSUES'} ({r['word_count']} words)")
        for i in r["issues"]:
            lines.append(f"- {i}")
    Path(path).write_text("\n".join(lines), encoding="utf-8")
    if also_to:
        d = Path(also_to) / "diagnostics"
        d.mkdir(parents=True, exist_ok=True)
        (d / "quality_report.md").write_text("\n".join(lines), encoding="utf-8")
