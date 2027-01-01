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

    if "Slife Strife" not in text:
        issues.append("AUTHOR: missing Slife Strife credit")

    for c in getattr(spec, "characters", []) or []:
        name = c.get("name") if isinstance(c, dict) else str(c)
        if name and name not in text:
            issues.append(f"CHARACTER: {name} never appears")

    return {"word_count": wc, "issues": issues, "passed": not issues}


def report(results, path):
    lines = ["# Quality Assurance Report", ""]
    for title, r in results.items():
        lines.append(f"## {title}: {'PASS' if r['passed'] else 'ISSUES'} ({r['word_count']} words)")
        for i in r["issues"]:
            lines.append(f"- {i}")
    Path(path).write_text("\n".join(lines), encoding="utf-8")
