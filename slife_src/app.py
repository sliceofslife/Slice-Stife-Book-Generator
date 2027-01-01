"""Slife Strife Publishing Engine — main GUI.

Flow:
  1. First launch → required API wizard
  2. Optional second free API prompt
  3. Main screen: genre/auto · effort sliders · generate one book
Research runs automatically when generating (not a separate required step).
"""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
import json
from pathlib import Path

from slife_engine.config import OUT, DATA, load_settings, save_settings
from slife_engine import market, manuscript, bible, illustrations, qc, export, llm, publish
from slife_engine.image_wizard import open_image_wizard
from slife_engine.illustrations import SCOPE_LABELS, STYLE_LABELS, resolve_scope, STYLE_IDS
from slife_engine import effort
from slife_engine.api_wizard import ApiWizard, PRIVACY
from slife_engine.effort import SCALE_LABELS, RECOMMENDED
from slife_engine.market import GENRES


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Slife Strife Publishing Engine V1.3")
        self.geometry("920x760")
        self.state = {"niches": [], "books": []}
        self._build_main()
        self.after(200, self._startup_flow)

    # ------------------------------------------------------------------ UI
    def _build_main(self):
        top = ttk.Frame(self)
        top.pack(fill="x", padx=12, pady=8)
        ttk.Label(
            top,
            text="Generate one researched ebook. API required. Research runs automatically.",
            wraplength=700,
        ).pack(anchor="w")

        # Genre mode
        gfr = ttk.LabelFrame(self, text="What to write", padding=8)
        gfr.pack(fill="x", padx=12, pady=4)
        self.genre_mode = tk.StringVar(value="auto")
        ttk.Radiobutton(
            gfr,
            text="Let research decide (full auto)",
            variable=self.genre_mode,
            value="auto",
            command=self._on_genre_mode,
        ).pack(anchor="w")
        row = ttk.Frame(gfr)
        row.pack(fill="x", pady=2)
        ttk.Radiobutton(
            row,
            text="Choose genre:",
            variable=self.genre_mode,
            value="pick",
            command=self._on_genre_mode,
        ).pack(side="left")
        self.genre_var = tk.StringVar(value="Mystery & Thriller")
        self.genre_combo = ttk.Combobox(
            row,
            textvariable=self.genre_var,
            values=list(GENRES),
            state="disabled",
            width=28,
        )
        self.genre_combo.pack(side="left", padx=6)
        ttk.Label(gfr, text="Optional focus (one line):").pack(anchor="w")
        self.focus_var = tk.StringVar()
        ttk.Entry(gfr, textvariable=self.focus_var, width=70).pack(fill="x", pady=2)
        self.genre_hint = ttk.Label(
            gfr, text="Will pick genre and niche from current research.", foreground="#333"
        )
        self.genre_hint.pack(anchor="w")

        # Effort sliders
        efr = ttk.LabelFrame(self, text="Effort (Recommended defaults for ~2 free APIs)", padding=8)
        efr.pack(fill="x", padx=12, pady=6)
        s0 = load_settings()
        self.effort_vars = {}
        dials = [
            ("effort_length", "Length", s0.get("effort_length", RECOMMENDED["effort_length"])),
            ("effort_detail", "Detail / expansion", s0.get("effort_detail", RECOMMENDED["effort_detail"])),
            ("effort_polish", "Polish + continuity", s0.get("effort_polish", RECOMMENDED["effort_polish"])),
            ("effort_research", "Research depth", s0.get("effort_research", RECOMMENDED["effort_research"])),
        ]
        for key, label, default in dials:
            fr = ttk.Frame(efr)
            fr.pack(fill="x", pady=3)
            ttk.Label(fr, text=label, width=18).pack(side="left")
            var = tk.IntVar(value=int(default))
            self.effort_vars[key] = var
            ttk.Label(fr, text=SCALE_LABELS[0], width=8).pack(side="left")
            scale = ttk.Scale(
                fr,
                from_=0,
                to=4,
                orient="horizontal",
                variable=var,
                command=lambda _v, k=key: self._on_effort_change(),
            )
            scale.pack(side="left", fill="x", expand=True, padx=4)
            ttk.Label(fr, text=SCALE_LABELS[4], width=8).pack(side="left")
            val_lbl = ttk.Label(fr, text=SCALE_LABELS[int(default)], width=10)
            val_lbl.pack(side="left")
            self.effort_vars[key + "_lbl"] = val_lbl

        btnrow = ttk.Frame(efr)
        btnrow.pack(fill="x", pady=4)
        ttk.Button(btnrow, text="Reset to Recommended", command=self._reset_recommended).pack(
            side="left", padx=4
        )
        ttk.Button(btnrow, text="Apply effort to settings", command=self._apply_effort).pack(
            side="left", padx=4
        )

        self.estimate_lbl = ttk.Label(efr, text="", font=("", 10, "bold"), wraplength=860)
        self.estimate_lbl.pack(anchor="w", pady=4)

        # Actions
        afr = ttk.Frame(self)
        afr.pack(fill="x", padx=12, pady=8)
        ttk.Button(afr, text="Generate One Book", command=self.generate_one).pack(side="left", padx=4)
        ttk.Button(afr, text="API Setup…", command=lambda: self.open_api_wizard("any")).pack(
            side="left", padx=4
        )
        ttk.Button(afr, text="Book Bible", command=self.view_bible).pack(side="left", padx=4)
        ttk.Button(afr, text="Export last book", command=self.do_export).pack(side="left", padx=4)
        ttk.Button(afr, text="QC last book", command=self.review).pack(side="left", padx=4)
        ttk.Button(afr, text="Export Diagnostic Report", command=self.export_diagnostics).pack(
            side="left", padx=4)

        
        # ---- Illustration Studio (cover last, optional chapter art) ----
        ifr = ttk.LabelFrame(
            self,
            text="Illustration Studio — cover is created last from the finished book",
            padding=8,
        )
        ifr.pack(fill="x", padx=12, pady=6)
        ttk.Label(
            ifr,
            text="Uses a short art brief (title, hook, chapter summaries) — not the full manuscript. "
            "Text EPUB export stays available without illustration.",
            wraplength=860,
        ).pack(anchor="w")

        srow = ttk.Frame(ifr)
        srow.pack(fill="x", pady=4)
        ttk.Label(srow, text="Scope", width=10).pack(side="left")
        self.ill_scope = tk.IntVar(value=int(load_settings().get("illustration_scope", 0)))
        self.ill_scope_lbl = ttk.Label(srow, text=SCOPE_LABELS[self.ill_scope.get()], width=28)
        ttk.Scale(
            srow, from_=0, to=2, orient="horizontal", variable=self.ill_scope,
            command=lambda e: self._on_ill_scope(),
        ).pack(side="left", fill="x", expand=True, padx=4)
        self.ill_scope_lbl.pack(side="left")

        strow = ttk.Frame(ifr)
        strow.pack(fill="x", pady=2)
        ttk.Label(strow, text="Style", width=10).pack(side="left")
        self.ill_style = tk.IntVar(value=int(load_settings().get("illustration_style", 1)))
        self.ill_style_lbl = ttk.Label(strow, text=STYLE_LABELS[self.ill_style.get()], width=28)
        ttk.Scale(
            strow, from_=0, to=2, orient="horizontal", variable=self.ill_style,
            command=lambda e: self._on_ill_style(),
        ).pack(side="left", fill="x", expand=True, padx=4)
        self.ill_style_lbl.pack(side="left")

        brow = ttk.Frame(ifr)
        brow.pack(fill="x", pady=4)
        ttk.Button(brow, text="Image API Setup…", command=self.open_image_api_wizard).pack(side="left", padx=4)
        ttk.Button(brow, text="Generate Cover / Illustrations", command=self.generate_illustrations).pack(
            side="left", padx=4
        )
        ttk.Button(brow, text="Export text ebook (EPUB/DOCX/PDF)", command=self.do_export).pack(
            side="left", padx=4
        )
        ttk.Label(
            ifr,
            text="Tip: Generate One Book first. Then run illustrations so the cover matches the finished story.",
            wraplength=860,
        ).pack(anchor="w")


        # Live progress, based on completed chapter checkpoints.
        self.progress_label = ttk.Label(self, text="Ready to generate")
        self.progress_label.pack(fill="x", padx=12, pady=(6, 0))
        self.progress_value = tk.DoubleVar(value=0)
        self.progress_bar = ttk.Progressbar(self, variable=self.progress_value,
                                            maximum=100, mode="determinate")
        self.progress_bar.pack(fill="x", padx=12, pady=3)
        self.progress_pct = ttk.Label(self, text="0%")
        self.progress_pct.pack(anchor="e", padx=12)
        self._progress_dir = None
        self._progress_active = False
        self._progress_finished = False
        self._progress_start = None
        self.after(500, self._progress_tick)

        # Status / log
        self.book_text = scrolledtext.ScrolledText(self, height=10, wrap="word")
        self.book_text.pack(fill="both", expand=True, padx=12, pady=4)
        self.log = scrolledtext.ScrolledText(self, height=7, wrap="word")
        self.log.pack(fill="x", padx=12, pady=4)
        self._log(PRIVACY)
        self._on_effort_change()
        self._on_genre_mode()

    def _log(self, m):
        self.log.insert("end", m + "\n")
        self.log.see("end")

    def _on_genre_mode(self):
        if self.genre_mode.get() == "auto":
            self.genre_combo.config(state="disabled")
            self.genre_hint.config(text="Will pick genre and niche from current research.")
        else:
            self.genre_combo.config(state="readonly")
            self.genre_hint.config(
                text=f"Will research niches inside {self.genre_var.get()} only."
            )

    def _resolved_effort(self):
        return effort.resolve(
            int(self.effort_vars["effort_length"].get()),
            int(self.effort_vars["effort_detail"].get()),
            int(self.effort_vars["effort_polish"].get()),
            int(self.effort_vars["effort_research"].get()),
        )

    def _on_effort_change(self, *_):
        for key in ("effort_length", "effort_detail", "effort_polish", "effort_research"):
            v = int(round(float(self.effort_vars[key].get())))
            self.effort_vars[key].set(v)
            self.effort_vars[key + "_lbl"].config(text=SCALE_LABELS[v])
        r = self._resolved_effort()
        try:
            chain = llm.configured_backends() or ["openrouter"]
        except Exception:
            chain = ["openrouter"]
        est = effort.estimate_minutes(r, chain)
        self.estimate_lbl.config(text="Estimate: " + est["summary"])

    def _reset_recommended(self):
        for k, v in RECOMMENDED.items():
            if k in self.effort_vars:
                self.effort_vars[k].set(v)
        self._on_effort_change()

    def _apply_effort(self):
        r = self._resolved_effort()
        s = effort.apply_to_settings(r)
        save_settings(s)
        est = effort.estimate_minutes(r, llm.configured_backends() or ["openrouter"])
        self._log("Effort applied. " + est["summary"])
        messagebox.showinfo("Effort saved", est["summary"])

    # -------------------------------------------------------------- startup
    def _startup_flow(self):
        chain = llm.configured_backends()
        s = load_settings()
        if not chain:
            self.open_api_wizard("first", required=True)
            return
        if len(chain) < 2 and not s.get("second_api_prompt_done"):
            self.open_api_wizard("second", required=False)
            return
        self._log("API chain: " + " -> ".join(chain))
        self._on_effort_change()

    def open_api_wizard(self, mode="any", required=False):
        def on_saved(settings):
            self._log("API saved. Chain: " + " -> ".join(llm.configured_backends()))
            self._on_effort_change()
            # After first key, offer second if needed
            if mode == "first" and len(llm.configured_backends()) < 2:
                self.after(300, lambda: self.open_api_wizard("second"))

        ApiWizard(self, on_saved=on_saved, mode=mode, required=required)

    # -------------------------------------------------------------- generate
    def run_bg(self, fn):
        def wrap():
            try:
                fn()
            except Exception as e:
                import traceback
                tb = traceback.format_exc()
                msg = f"{type(e).__name__}: {e}"

                def fail():
                    # release the duplicate-run guard so the user can try again
                    self._progress_active = False
                    self._progress_finished = False
                    try:
                        self.progress_label.config(text="Stopped with an error — see log")
                    except Exception:
                        pass
                    self._log("ERROR: " + msg)
                    print(tb, flush=True)
                    messagebox.showerror("Error", msg)

                self.after(0, fail)

        threading.Thread(target=wrap, daemon=True).start()

    def _progress_tick(self):
        # Tk widgets are updated only from this main-thread callback.
        if self._progress_active:
            from time import monotonic
            elapsed = int(monotonic() - self._progress_start) if self._progress_start else 0
            if self._progress_finished:
                self.progress_value.set(100)
                done_txt = getattr(self, "_progress_status", "") or "Book generated"
                self.progress_label.config(text=f"{done_txt} | {elapsed // 60}m {elapsed % 60}s")
                self.progress_pct.config(text="100%")
                self._progress_active = False
            else:
                files = []
                if self._progress_dir:
                    files = sorted(self._progress_dir.glob("chapter_[0-9][0-9].md"))
                completed = sum(1 for f in files if f.is_file() and f.stat().st_size > 200)
                total = max(1, int(load_settings().get("chapters_per_book", 12)))
                if completed:
                    pct = min(95, 15 + int(80 * min(completed, total) / total))
                    label = f"Writing book: {completed}/{total} chapters saved"
                elif self._progress_dir:
                    pct = 10
                    label = "Preparing outline and first chapter"
                else:
                    pct = 0
                    label = "Researching market and choosing a book concept"
                self.progress_value.set(pct)
                self.progress_pct.config(text=f"{pct}%")
                self.progress_label.config(text=f"{label} | {elapsed // 60}m {elapsed % 60}s elapsed")
        self.after(1000, self._progress_tick)

    def generate_one(self):
        from time import monotonic
        if self._progress_active:
            self._log("Generation already running. Please wait.")
            return
        self._progress_active = True
        self._progress_finished = False
        self._progress_dir = None
        self._progress_start = monotonic()
        self._log("Starting market research...")
        def work():
            chain = llm.require_api()
            self.after(0, lambda: self._log("API chain: " + " -> ".join(chain)))

            # Apply effort before run
            # niche chosen first below; effort re-applied with genre after research

            self.after(0, lambda: self._log("Researching niche…"))
            results, status = market.research_all()
            mode = self.genre_mode.get()
            if mode == "pick":
                g = self.genre_var.get()
                niches = market.select_niches(results, genres=[g], n=1)
                self.after(
                    0,
                    lambda: self._log(
                        f"Genre locked: {g} · mode={status.get('mode')} · niche={niches[0]['name'] if niches else '?'}"
                    ),
                )
            else:
                niches = market.select_niches(results, n=1)
                self.after(
                    0,
                    lambda: self._log(
                        f"Auto research · mode={status.get('mode')} · "
                        f"{niches[0]['genre']}: {niches[0]['name']}" if niches else "no niche"
                    ),
                )
            if not niches:
                raise RuntimeError("Research returned no niches.")
            niche = niches[0]
            # Genre-aware competitive length for this niche
            r = effort.resolve(
                int(self.effort_vars["effort_length"].get()),
                int(self.effort_vars["effort_detail"].get()),
                int(self.effort_vars["effort_polish"].get()),
                int(self.effort_vars["effort_research"].get()),
                genre=niche.get("genre"),
            )
            s = effort.apply_to_settings(r)
            save_settings(s)
            self.after(0, lambda: self._log(
                f"Length target ~{r['target_words']} words (floor {r['qc_floor']}) for {niche.get('genre')}"
            ))
            focus = (self.focus_var.get() or "").strip()
            if focus:
                niche = dict(niche)
                niche["name"] = f"{niche['name']} ({focus})"
                niche["rationale"] = (niche.get("rationale") or "") + f" User focus: {focus}"

            self.state["niches"] = [niche]
            market.research_report(results, status, [niche], OUT / "market_research_report.md")

            self.after(
                0,
                lambda: self._log(
                    f"Writing one book via {chain[0]} "
                    f"(expand_passes={s.get('expand_passes', 1)}) — this takes time…"
                ),
            )
            try:
                warns = llm.check_daily_capacity(int(r.get("estimated_calls", 0)))
            except Exception:
                warns = []
            for w in warns:
                self.after(0, lambda w=w: self._log("LIMIT WARNING: " + w))
            spec, _ = manuscript.build_book(niche["genre"], niche["name"])
            # attach research colour for originality brief
            spec_dict = spec.to_dict()
            spec_dict["reference_signals"] = niche.get("reference_signals") or []
            spec_dict["niche"] = niche.get("name") or spec_dict.get("niche")
            safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in spec.title.lower())
            cache_dir = DATA / "chapters" / safe
            self._progress_dir = cache_dir
            spec, text = llm.generate_book_llm(spec_dict, cache_dir)
            if getattr(spec, "word_count", 0) < 500:
                raise RuntimeError(
                    f"Model returned a short book ({getattr(spec, 'word_count', 0)} words). "
                    "Check APIs and try again."
                )
            bible.add_book(spec.to_dict())
            self.state["books"] = [(spec, text, str(cache_dir / "full.md"))]

            # QC
            report = qc.check(text, spec)
            qc.report({spec.title: report}, OUT / "qa_report.md", also_to=cache_dir)
            status = getattr(spec, "generation_status", "complete")
            problems = getattr(spec, "generation_problems", []) or []

            def show():
                self._progress_status = (
                    "Book complete" if status == "complete" else "Finished WITH DEFICIENCIES")
                self._progress_finished = True
                self.book_text.delete("1.0", "end")
                self.book_text.insert(
                    "end",
                    f"{spec.title} ({spec.genre})\n"
                    f"Status: {status.upper()}\n"
                    f"{spec.word_count} words · QC {'PASS' if report.get('passed') else 'ISSUES'}\n"
                    + ("".join(f"  - {p}\n" for p in problems[:8]))
                    + f"Diagnostics: data/chapters/{safe}/diagnostics/generation_report.md\n"
                    f"{spec.narrator}\n{spec.structure}\n\n"
                    f"Saved under data/chapters/{safe}/ and ready for Export.",
                )
                self._log(
                    f"Done: {spec.title} — {spec.word_count} words · "
                    f"backend trail in usage log"
                )

            self.after(0, show)

        self.run_bg(work)

    def export_diagnostics(self):
        """Bundle the last book's Production Black Box into one shareable report."""
        from slife_engine import blackbox
        books = self.state.get("books") or []
        if books:
            book_dir = Path(books[0][2]).parent
        else:
            dirs = [d for d in (DATA / "chapters").glob("*") if (d / "diagnostics").exists()]
            if not dirs:
                self._log("No diagnostics yet — generate a book first.")
                return
            book_dir = max(dirs, key=lambda d: (d / "diagnostics").stat().st_mtime)
        try:
            path = blackbox.export_diagnostic_report(book_dir)
            self._log(f"Diagnostic report saved: {path}")
            messagebox.showinfo("Diagnostic report", f"Saved to:\n{path}")
        except Exception as e:
            self._log(f"Diagnostic export failed: {e}")

    def review(self):
        if not self.state.get("books"):
            self._log("Generate a book first.")
            return
        for spec, text, _ in self.state["books"]:
            r = qc.check(text, spec)
            self._log(f"{spec.title}: {'PASS' if r['passed'] else 'ISSUES'} ({r['word_count']} words)")
            qc.report({spec.title: r}, OUT / "qa_report.md")

    def do_export(self):
        if not self.state.get("books"):
            self._log("Generate a book first.")
            return

        def work():
            for spec, text, cache_path in self.state["books"]:
                safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in spec.title.lower())
                d = OUT / safe
                # Prefer existing studio cover; else quick cover_only so export is complete
                cover = d / "illustrations" / "cover.png"
                illus = sorted((d / "illustrations").glob("chapter_*.png")) if (d / "illustrations").exists() else []
                if not cover.exists():
                    self.after(0, lambda: self._log("No studio cover yet — generating cover-only for export…"))
                    cache_dir = Path(cache_path).parent if cache_path else None
                    illus, cover = illustrations.generate(
                        spec, d / "illustrations", scope="cover_only",
                        summaries=getattr(spec, "chapter_summaries", None),
                        cache_dir=cache_dir,
                    )
                files = export.export_all(spec, text, cover, illus, d)
                publish.write_publish_pack(
                    spec, text, d, files=files, summaries=getattr(spec, "chapter_summaries", None)
                )
                self.after(0, lambda: self._log(f"Exported {spec.title}: {export.validate(files)} + KDP pack"))

        self.run_bg(work)

    def _on_ill_scope(self, *_):
        v = int(round(float(self.ill_scope.get())))
        self.ill_scope.set(v)
        self.ill_scope_lbl.config(text=SCOPE_LABELS[v])

    def _on_ill_style(self, *_):
        v = int(round(float(self.ill_style.get())))
        self.ill_style.set(v)
        self.ill_style_lbl.config(text=STYLE_LABELS[v])

    def open_image_api_wizard(self):
        open_image_wizard(self, log=self._log)

    def generate_illustrations(self):
        if not self.state.get("books"):
            self._log("Generate a book first — cover is created last from the finished manuscript brief.")
            messagebox.showinfo(
                "Need a book",
                "Generate One Book first. Illustration Studio builds the cover from the finished book brief.",
            )
            return
        scope_i = int(round(float(self.ill_scope.get())))
        style_i = int(round(float(self.ill_style.get())))
        scope = resolve_scope(scope_i)
        style = STYLE_IDS[style_i]
        s = load_settings()
        s["illustration_scope"] = scope_i
        s["illustration_style"] = style_i
        save_settings(s)

        def work():
            for spec, text, cache_path in self.state["books"]:
                safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in spec.title.lower())
                d = OUT / safe / "illustrations"
                cache_dir = Path(cache_path).parent if cache_path else None

                def prog(msg):
                    self.after(0, lambda m=msg: self._log(m))

                self.after(0, lambda: self._log(
                    f"Illustration Studio: scope={SCOPE_LABELS[scope_i]}, style={STYLE_LABELS[style_i]}"
                ))
                illus, cover = illustrations.generate(
                    spec,
                    d,
                    scope=scope,
                    style=style,
                    summaries=getattr(spec, "chapter_summaries", None),
                    cache_dir=cache_dir,
                    progress=prog,
                )
                # also refresh export pack with cover
                files = export.export_all(spec, text, cover, illus, OUT / safe)
                publish.write_publish_pack(
                    spec, text, OUT / safe, files=files,
                    summaries=getattr(spec, "chapter_summaries", None),
                )
                self.after(0, lambda: self._log(
                    f"Illustrations done for {spec.title}: cover={cover} · {len(illus)} chapter images · export refreshed"
                ))

        self.run_bg(work)


    def view_bible(self):
        win = tk.Toplevel(self)
        win.title("Book Bible")
        win.geometry("640x480")
        txt = scrolledtext.ScrolledText(win, wrap="word")
        txt.pack(fill="both", expand=True)
        txt.insert("end", json.dumps(bible.load(), indent=2))
        self._log(bible.summary())


if __name__ == "__main__":
    App().mainloop()
