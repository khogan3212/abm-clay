"""Load per-signal outreach guidance from docs/signals/*.md.

The MD files are the source of truth. This module reads them at startup and
exposes the 'Outreach guidance for Gemini' section per signal type as a string
that gets pasted into the Gemini prompt.
"""

import re
from pathlib import Path

SIGNALS_DIR = Path(__file__).resolve().parent.parent / "docs" / "signals"

# Section header in the MD files that marks the start of Gemini-relevant content
GUIDANCE_HEADER = "## Outreach guidance for Gemini"


def _extract_guidance_section(md_text: str) -> str:
    """Return the guidance section, up to the next '## ' heading."""
    lines = md_text.splitlines()
    in_section = False
    out: list[str] = []
    for line in lines:
        if line.strip() == GUIDANCE_HEADER:
            in_section = True
            continue
        if in_section and line.startswith("## ") and line.strip() != GUIDANCE_HEADER:
            break
        if in_section:
            out.append(line)
    return "\n".join(out).strip()


def _drop_placeholders(guidance: str) -> str:
    """Remove "*(TODO ...)*" notes, then any subsection left with nothing in it."""
    text = re.sub(r"\*\(TODO.*?\)\*", "", guidance, flags=re.DOTALL)
    text = "\n".join(line for line in text.splitlines() if "TODO" not in line)
    parts = re.split(r"^(?=### )", text, flags=re.MULTILINE)
    kept = [p.strip() for p in parts if re.sub(r"\A### .*", "", p).strip()]
    return "\n\n".join(kept)


def _load_all() -> dict[str, str]:
    contexts: dict[str, str] = {}
    if not SIGNALS_DIR.exists():
        return contexts
    for md_path in SIGNALS_DIR.glob("*.md"):
        if md_path.name == "README.md":
            continue
        slug = md_path.stem
        text = md_path.read_text(encoding="utf-8")
        guidance = _drop_placeholders(_extract_guidance_section(text))
        if guidance:  # a file with only TODO notes is a stub
            contexts[slug] = guidance
    return contexts


_SIGNAL_CONTEXTS: dict[str, str] | None = None


def get_signal_context(signal_type: str) -> str:
    """Return the Gemini guidance text for a signal type, or empty string if none."""
    global _SIGNAL_CONTEXTS
    if _SIGNAL_CONTEXTS is None:
        _SIGNAL_CONTEXTS = _load_all()
    return _SIGNAL_CONTEXTS.get(signal_type, "")


def reload_contexts() -> None:
    """Force a reload from disk. Useful in dev when you edit MD files."""
    global _SIGNAL_CONTEXTS
    _SIGNAL_CONTEXTS = _load_all()


def list_loaded_signals() -> list[str]:
    """Return the slugs of all signal types that have non-stub guidance loaded."""
    global _SIGNAL_CONTEXTS
    if _SIGNAL_CONTEXTS is None:
        _SIGNAL_CONTEXTS = _load_all()
    return sorted(_SIGNAL_CONTEXTS.keys())
