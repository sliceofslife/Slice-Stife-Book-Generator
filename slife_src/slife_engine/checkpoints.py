"""Safe chapter checkpoints for interrupted book generation.

This module is intentionally independent of the existing generation pipeline until
integration tests confirm the resume behavior. It never deletes an existing chapter.
"""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path


def save_text(path: str | Path, text: str, minimum_words: int = 1) -> Path:
    """Atomically replace a checkpoint after validating its contents."""
    target = Path(path)
    if not isinstance(text, str) or len(text.split()) < minimum_words:
        raise ValueError("Checkpoint content is empty or shorter than required")
    target.parent.mkdir(parents=True, exist_ok=True)
    temp_name = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n",
                                         dir=target.parent, prefix=".checkpoint-", suffix=".tmp",
                                         delete=False) as stream:
            temp_name = stream.name
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, target)
        return target
    finally:
        if temp_name and Path(temp_name).exists():
            Path(temp_name).unlink()


def load_text(path: str | Path, minimum_words: int = 1) -> str | None:
    """Return a usable checkpoint, or None if absent/invalid."""
    target = Path(path)
    if not target.is_file():
        return None
    try:
        text = target.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None
    return text if len(text.split()) >= minimum_words else None


def checkpoint_status(folder: str | Path, chapter_count: int, minimum_words: int = 1) -> dict:
    """Report completed/missing chapter indexes without modifying files."""
    if chapter_count < 1:
        raise ValueError("chapter_count must be positive")
    root = Path(folder)
    complete = [i for i in range(1, chapter_count + 1)
                if load_text(root / f"chapter_{i:02d}.md", minimum_words) is not None]
    return {"completed": complete,
            "missing": [i for i in range(1, chapter_count + 1) if i not in complete],
            "total": chapter_count}
