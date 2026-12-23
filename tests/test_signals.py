from app import signals
from app.signals import (
    _drop_placeholders,
    _extract_guidance_section,
    get_signal_context,
    list_loaded_signals,
)


def test_hiring_intelligence_loads():
    """The canonical signal MD file should be loaded with non-empty guidance."""
    ctx = get_signal_context("hiring_intelligence")
    assert ctx, "hiring_intelligence guidance should be loaded from MD"
    assert "HOOKS THAT WORK" in ctx.upper() or "Hooks that work" in ctx


def test_stubs_are_not_loaded():
    assert list_loaded_signals() == ["hiring_intelligence"]


def test_half_filled_file_loads_without_its_todo_notes(tmp_path, monkeypatch):
    (tmp_path / "pixel_intent.md").write_text(
        "## Outreach guidance for Gemini\n\n### Hooks that work\nAsk about the pixel.\n\n"
        "### Hooks to avoid\n*(TODO: likely (maybe) anything pushy;\nask the team)*\n\n"
        "### Tone\nCalm.\n*(TODO)*\n"
    )
    monkeypatch.setattr(signals, "SIGNALS_DIR", tmp_path)
    assert signals._load_all() == {
        "pixel_intent": "### Hooks that work\nAsk about the pixel.\n\n### Tone\nCalm."
    }


def test_finished_guidance_is_left_alone():
    path = signals.SIGNALS_DIR / "hiring_intelligence.md"
    guidance = _extract_guidance_section(path.read_text(encoding="utf-8"))
    assert _drop_placeholders(guidance) == guidance


def test_extract_guidance_section():
    md = """# Title

## Other section
not me

## Outreach guidance for Gemini

This is the guidance.

### subsection
sub content

## Sample (good) opener
not me either
"""
    extracted = _extract_guidance_section(md)
    assert "This is the guidance." in extracted
    assert "sub content" in extracted
    assert "not me either" not in extracted
    assert "not me" not in extracted


def test_unknown_signal_returns_empty():
    assert get_signal_context("does_not_exist") == ""
