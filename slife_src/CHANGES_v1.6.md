# Slife Strife Book Generator: v1.6 update (length fix + Production Black Box)

## How to install (safe)
1. Back up your whole `slife_src` folder first (copy it to `slife_src_backup_v1.5`).
2. Copy the files from this package's `slife_src/` over yours (same paths). Keep your own `slife_engine/__init__.py` (not included). Nothing in
   `data/` is included, so your manuscripts and settings.json are not touched.
3. Check it compiles:  `python -m py_compile app.py run.py continue_manuscript.py slife_engine\llm.py`
4. Run the offline tests (no API calls):  `pip install pytest` then `python -m pytest tests -q`
5. Open the app: `python -u app.py`

## Before your next full run
- Click **Apply effort to settings** once so the new per-call token budget is saved.
- Waiting is now automatic (`"pacing": "auto"`, the default). The fixed 70-second pause is
  no longer used. Groq reports its remaining tokens-per-minute and requests-per-day on every
  reply; the app reads that and waits only when the window is nearly used (plus ~6.5s spacing
  for Groq's 10 requests/minute, ~3.2s for OpenRouter's 20/minute on free models).
  Rate-limit errors still honor the provider's "retry after" time.
  To go back to the old behavior set `"pacing": "fixed"` (then `otpm_wait_seconds` is used; 0 now really means 0).
- Before writing, the app checks your daily allowance (OpenRouter's key status and Groq's
  last reported numbers) and prints a LIMIT WARNING if the book needs more requests than you have left today.
  If a provider's daily allowance is used up, the app switches to your other provider; if both run out,
  progress is saved and you can run again after the daily reset.

## Lengthen the existing book without touching it
    python continue_manuscript.py island_working_life --trial 2
Copies the book to `data/chapters/island_working_life_extended/`, extends chapters 1-2 only.
Read them. If you like the result:
    python continue_manuscript.py island_working_life
Original folder is never written. Originals of each chapter are also kept in the copy's `originals/`.

## What changed
Length (the real cause was a 900-token cap: every chapter was ~650-740 words and 12 of 14 stop mid-sentence):
- Chapters are written in appended segments (~900 words/call) until the chapter target is met.
- Each call gets enough tokens to finish (about 1,640 instead of 900).
- Truncated output (provider says it was cut off, or no final punctuation) is trimmed to the last full sentence.
- Expansion now ADDS after the last sentence instead of rewriting the chapter into 900 tokens.
- Polish works in ~700-word passages and keeps a revision only if it is at least 95% as long, not cut off,
  and ends cleanly; otherwise the original passage is kept.
- Whole-book length gate loops on word count (max 4 rounds, stops early if it stops gaining).
- Runs that miss the target or have broken chapter endings are marked **completed with deficiencies**
  in the app, the report and status.json (no more "success" at 26%).
- Removed the random canned lines ("He didn't answer right away.") the humaniser inserted.
- `<think>` reasoning blocks from Qwen-style models are stripped before counting words.
- Chapter headings are now "Chapter N" instead of the full outline sentence.
- Summaries read the chapter's beginning AND ending.

Production Black Box (`data/chapters/<book>/diagnostics/`):
- production_log.jsonl: every call, wait, retry, fallback, checkpoint, error.
- chapter_metrics.csv: per segment/polish pass, with provider, model, seconds, tokens, stop reason,
  target vs actual words, before/after, net change, accepted, truncated.
- revision_history.json + snapshots/: text after each pass (accepted and rejected).
- errors.log, generation_report.md, quality_report.md.
- API keys and "Bearer" headers are redacted; prompts and model reasoning are not logged.
- New button: **Export Diagnostic Report** bundles it into one Markdown file.

Reliability:
- Chapter, outline, summary and full.md writes are atomic (temp file then rename).
- Draft is checkpointed before polishing, so a crash doesn't lose it.
- max_model_calls is now per run (it used to count lifetime calls, so the app would stop working after ~4 books).
- Rate-limit errors honor the provider's Retry-After and back off longer.
- Time estimate uses your real pause setting.
- If generation crashes, the app releases the "already running" lock and shows the error
  (before, you had to restart the app).
- `python run.py` no longer crashes with KeyError 'google'.
- QC now flags chapters that end mid-sentence, leftover canned filler lines, and deficient runs.

## Not done yet (next)
- Continuity: facts list (steps, lens weight, power source, who is alive) + per-chapter beat check.
- Memoir title vs thriller template mismatch; "12-chapter" structure text vs 14 chapters.
- Integration with the branch's checkpoints.py/export.py, and merging into GitHub.
- Completion screen with Open Folder/Export buttons; live stage-level progress.
