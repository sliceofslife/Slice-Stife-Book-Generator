"""API Setup wizard: first-run required key, optional second free API, step-by-step guides.

Keys stay only in local data/settings.json. Nothing is uploaded.
"""
from __future__ import annotations

import webbrowser
from tkinter import ttk, messagebox, scrolledtext
import tkinter as tk

from .api_catalog import API_PROVIDERS, by_name
from .config import load_settings, save_settings
from . import llm

PRIVACY = (
    "Privacy: Slife Strife never collects your API keys or account data. "
    "Keys are stored only in local file data/settings.json on this computer. "
    "Signup happens on the provider's own website. Nothing is uploaded to us."
)


def free_providers():
    return [p for p in API_PROVIDERS if p.get("free") and p["id"] != "template"]


class ApiWizard(tk.Toplevel):
    """Add or change one API key. mode: any | first | second."""

    def __init__(self, master, on_saved=None, mode: str = "any", required: bool = False):
        super().__init__(master)
        self.on_saved = on_saved
        self.mode = mode
        self.required = required
        if mode == "first":
            self.title("Welcome — add your first API key")
        elif mode == "second":
            self.title("Recommended — add a second free API")
        else:
            self.title("API Setup")
        self.geometry("720x660")
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self._build()

    def _on_close(self):
        if self.required and not llm.configured_backends():
            messagebox.showwarning(
                "API required",
                "You need at least one API key to generate books.\n\n" + PRIVACY,
                parent=self,
            )
            return
        if self.mode == "second":
            if messagebox.askyesno(
                "Skip second API?",
                "With only one free API, rate-limits can pause generation and quality may vary.\n\n"
                "Skip anyway?",
                parent=self,
            ):
                s = load_settings()
                s["second_api_prompt_done"] = True
                save_settings(s)
                self.destroy()
            return
        self.destroy()

    def _build(self):
        ban = ttk.Label(self, text=PRIVACY, wraplength=680)
        ban.pack(fill="x", padx=12, pady=8)

        if self.mode == "first":
            ttk.Label(
                self,
                text="Step 1 of setup: add a free LLM API key so the engine can write real chapters.",
                wraplength=680,
            ).pack(anchor="w", padx=12)
        elif self.mode == "second":
            ttk.Label(
                self,
                text="A second free API is recommended as fallback when the first is rate-limited.",
                wraplength=680,
            ).pack(anchor="w", padx=12)

        top = ttk.Frame(self)
        top.pack(fill="x", padx=12, pady=4)
        ttk.Label(top, text="Provider:").pack(side="left")
        providers = free_providers() if self.mode in ("first", "second") else API_PROVIDERS
        if self.mode == "second":
            have = set(llm.configured_backends())
            providers = [p for p in providers if p["backend"] not in have] or free_providers()
        names = [p["name"] for p in providers if p["id"] != "template"]
        if not names:
            names = [p["name"] for p in free_providers()]
        self.provider_var = tk.StringVar(value=names[0] if names else "Groq")
        self.combo = ttk.Combobox(
            top, textvariable=self.provider_var, values=names, state="readonly", width=36
        )
        self.combo.pack(side="left", padx=8)
        self.combo.bind("<<ComboboxSelected>>", lambda e: self._refresh_steps())

        btns = ttk.Frame(self)
        btns.pack(fill="x", padx=12, pady=4)
        ttk.Button(btns, text="Open signup page", command=self._open_signup).pack(side="left", padx=4)
        ttk.Button(btns, text="Open docs", command=self._open_docs).pack(side="left", padx=4)
        ttk.Button(btns, text="Paste key from clipboard", command=self._paste_key).pack(side="left", padx=4)
        if self.mode == "second":
            ttk.Button(btns, text="Skip for now", command=self._on_close).pack(side="right", padx=4)
        ttk.Button(btns, text="Save", command=self._save).pack(side="right", padx=4)

        ttk.Label(self, text="Step-by-step for this provider:").pack(anchor="w", padx=12)
        self.steps = scrolledtext.ScrolledText(self, height=12, wrap="word")
        self.steps.pack(fill="both", expand=True, padx=12, pady=4)

        key_fr = ttk.Frame(self)
        key_fr.pack(fill="x", padx=12, pady=6)
        ttk.Label(key_fr, text="API key:").pack(side="left")
        self.key_var = tk.StringVar()
        self.key_entry = ttk.Entry(key_fr, textvariable=self.key_var, show="*", width=56)
        self.key_entry.pack(side="left", padx=6, fill="x", expand=True)
        ttk.Button(key_fr, text="Show", command=self._toggle_show).pack(side="left")

        self.notes = ttk.Label(self, text="", wraplength=680)
        self.notes.pack(fill="x", padx=12, pady=4)
        self._show_key = False
        self._refresh_steps()

    def _provider(self):
        return by_name(self.provider_var.get()) or free_providers()[0]

    def _refresh_steps(self):
        p = self._provider()
        self.steps.delete("1.0", "end")
        free = "FREE / freemium" if p.get("free") else "Paid"
        lines = [f"{p['name']} — {free}", "", p.get("notes", ""), ""]
        for i, step in enumerate(p.get("steps") or [], 1):
            lines.append(f"{i}. {step}")
        lines += [
            "",
            "After you copy the key on the website, press Paste key from clipboard here.",
        ]
        self.steps.insert("1.0", "\n".join(lines))
        self.notes.config(
            text=f"Default model: {p.get('model_default') or '—'}  |  Backend id: {p.get('backend')}"
        )

    def _open_signup(self):
        p = self._provider()
        url = p.get("signup_url") or ""
        if not url:
            messagebox.showinfo("No signup", "This option needs no account.", parent=self)
            return
        try:
            self.attributes("-topmost", True)
        except Exception:
            pass
        webbrowser.open(url)
        messagebox.showinfo(
            "Signup opened",
            "Provider page opened in your browser.\n"
            "Copy the key, return here, press Paste key from clipboard.\n\n" + PRIVACY,
            parent=self,
        )

    def _open_docs(self):
        p = self._provider()
        url = p.get("docs_url") or p.get("signup_url") or ""
        if url:
            webbrowser.open(url)

    def _paste_key(self):
        try:
            clip = self.clipboard_get().strip()
        except Exception:
            clip = ""
        if not clip or len(clip) < 8:
            messagebox.showwarning(
                "Clipboard empty",
                "Copy the API key on the provider site first.",
                parent=self,
            )
            return
        self.key_var.set(clip)
        messagebox.showinfo("Key pasted", "Key loaded. Press Save when ready.", parent=self)

    def _toggle_show(self):
        self._show_key = not self._show_key
        self.key_entry.config(show="" if self._show_key else "*")

    def _save(self):
        p = self._provider()
        key = self.key_var.get().strip()
        if not key:
            messagebox.showwarning("No key", "Paste or type an API key first.", parent=self)
            return
        s = load_settings()
        backend = p.get("backend") or "openrouter"
        chain_before = llm.configured_backends()
        if backend == "groq":
            s["groq_api_key"] = key
        elif backend == "openrouter":
            s["openrouter_api_key"] = key
            s["llm_api_key"] = key
        elif backend == "openai":
            s["openai_api_key"] = key
            s["llm_api_key"] = key
        elif backend == "together":
            s["together_api_key"] = key
        if p.get("model_default") and not chain_before:
            s["llm_model"] = p["model_default"]
        if not chain_before:
            s["llm_backend"] = backend
            s["llm_primary"] = backend
        else:
            primary = s.get("llm_primary") or s.get("llm_backend")
            fb = s.get("llm_fallbacks") or []
            if isinstance(fb, str):
                fb = [x.strip() for x in fb.split(",") if x.strip()]
            if backend != primary and backend not in fb:
                fb.append(backend)
            s["llm_fallbacks"] = fb
        if self.mode == "second":
            s["second_api_prompt_done"] = True
        s["setup_complete"] = True
        save_settings(s)
        if self.on_saved:
            try:
                self.on_saved(s)
            except Exception:
                pass
        messagebox.showinfo("Saved", f"Saved {p['name']} locally.\n\n{PRIVACY}", parent=self)
        self.destroy()
