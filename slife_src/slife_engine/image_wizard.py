"""Image API setup wizard — separate from writing LLM keys."""
from __future__ import annotations

import webbrowser
from tkinter import ttk, messagebox, scrolledtext
import tkinter as tk

from .image_catalog import IMAGE_PROVIDERS, by_id
from .config import load_settings, save_settings

PRIVACY = (
    "Privacy: Image API keys stay only in local data/settings.json. "
    "Slife Strife does not collect keys. Signup is on the provider website."
)


def open_image_wizard(parent, log=None):
    win = tk.Toplevel(parent)
    win.title("Illustration API Setup")
    win.geometry("640x560")
    win.transient(parent)

    frm = ttk.Frame(win, padding=12)
    frm.pack(fill="both", expand=True)

    ttk.Label(frm, text="Illustration / Cover Image APIs", font=("", 12, "bold")).pack(anchor="w")
    ttk.Label(frm, text=PRIVACY, wraplength=600).pack(anchor="w", pady=6)

    names = [p["name"] for p in IMAGE_PROVIDERS]
    pick = tk.StringVar(value=names[0])
    ttk.Label(frm, text="Suggested free / low-cost image backends:").pack(anchor="w")
    cb = ttk.Combobox(frm, textvariable=pick, values=names, state="readonly", width=48)
    cb.pack(anchor="w", pady=4)

    steps = scrolledtext.ScrolledText(frm, height=10, wrap="word")
    steps.pack(fill="both", expand=True, pady=6)

    key_var = tk.StringVar()
    key_row = ttk.Frame(frm)
    key_row.pack(fill="x", pady=4)
    ttk.Label(key_row, text="API key (if required):").pack(side="left")
    key_entry = ttk.Entry(key_row, textvariable=key_var, width=48, show="*")
    key_entry.pack(side="left", padx=6)

    backend_var = tk.StringVar()

    def show_provider(*_):
        name = pick.get()
        p = next((x for x in IMAGE_PROVIDERS if x["name"] == name), IMAGE_PROVIDERS[0])
        backend_var.set(p["backend"])
        steps.delete("1.0", "end")
        steps.insert(
            "end",
            f"{p['name']}\n\n"
            f"Good for: {p['good_for']}\n"
            f"Free tier: {p['free_tier']}\n\n"
            "Steps:\n"
            + "\n".join(f"  {i+1}. {s}" for i, s in enumerate(p["steps"])),
        )
        if p.get("key_field"):
            key_entry.config(state="normal")
        else:
            key_var.set("")
            key_entry.config(state="disabled")

    def open_signup():
        name = pick.get()
        p = next((x for x in IMAGE_PROVIDERS if x["name"] == name), None)
        if p and p.get("signup_url"):
            webbrowser.open(p["signup_url"])
            if log:
                log(f"Opened signup: {p['signup_url']}")

    def save():
        s = load_settings()
        name = pick.get()
        p = next((x for x in IMAGE_PROVIDERS if x["name"] == name), IMAGE_PROVIDERS[0])
        s["image_backend"] = p["backend"]
        # keep local always as last fallback
        fb = s.get("image_fallbacks") or []
        if "local" not in fb:
            fb = list(fb) + ["local"]
        s["image_fallbacks"] = fb
        key = key_var.get().strip()
        if p.get("key_field") and key:
            s[p["key_field"]] = key
            if p["key_field"] != "image_api_key":
                s["image_api_key"] = key  # convenience
        save_settings(s)
        messagebox.showinfo("Saved", f"Image backend set to {p['name']}. Keys stay on this computer only.")
        if log:
            log(f"Image backend: {p['backend']}")
        win.destroy()

    btn = ttk.Frame(frm)
    btn.pack(fill="x", pady=8)
    ttk.Button(btn, text="Open signup page", command=open_signup).pack(side="left")
    ttk.Button(btn, text="Save image API", command=save).pack(side="right")
    ttk.Button(btn, text="Cancel", command=win.destroy).pack(side="right", padx=6)

    cb.bind("<<ComboboxSelected>>", show_provider)
    show_provider()
