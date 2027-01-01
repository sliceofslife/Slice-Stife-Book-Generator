from pathlib import Path
import sys
p = Path(sys.argv[1]) if len(sys.argv)>1 else Path('app.py')
s = p.read_text(encoding='utf-8')
if 'def _progress_tick(self):' in s:
    print('Progress patch already installed'); sys.exit(0)
needle='        # Status / log\n'
assert needle in s, 'Cannot find activity panel insertion point'
insert='''        # Live progress, based on completed chapter checkpoints.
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

'''
s=s.replace(needle,insert+needle,1)
needle='    def generate_one(self):\n'
assert needle in s
insert='''    def _progress_tick(self):
        # Tk widgets are updated only from this main-thread callback.
        if self._progress_active:
            from time import monotonic
            elapsed = int(monotonic() - self._progress_start) if self._progress_start else 0
            if self._progress_finished:
                self.progress_value.set(100)
                self.progress_label.config(text=f"Book generated successfully | {elapsed // 60}m {elapsed % 60}s")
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

'''
s=s.replace(needle,insert+needle,1)
needle='    def generate_one(self):\n        def work():\n'
assert needle in s
replace='''    def generate_one(self):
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
'''
s=s.replace(needle,replace,1)
needle='            cache_dir = DATA / "chapters" / safe\n'
assert needle in s
s=s.replace(needle,needle+'            self._progress_dir = cache_dir\n',1)
needle='            def show():\n                self.book_text.delete'
assert needle in s
s=s.replace(needle,'            def show():\n                self._progress_finished = True\n                self.book_text.delete',1)
# Mark failed tasks so the monitor does not imply work continues forever.
needle='                def show_error():\n                    self._log(error)'
if needle in s:
    s=s.replace(needle,'                def show_error():\n                    self._progress_active = False\n                    self.progress_label.config(text="Generation stopped with an error")\n                    self._log(error)',1)
backup=p.with_suffix('.py.before_progress')
backup.write_text(p.read_text(encoding='utf-8'),encoding='utf-8')
p.write_text(s,encoding='utf-8')
import py_compile
try: py_compile.compile(str(p),doraise=True)
except Exception:
    p.write_text(backup.read_text(encoding='utf-8'),encoding='utf-8')
    raise
print('Patched successfully. Backup:',backup)
