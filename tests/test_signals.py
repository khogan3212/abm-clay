from app.signals import _extract_guidance_section, get_signal_context, list_loaded_signals


def test_hiring_intelligence_loads():
    """The canonical signal MD file should be loaded with non-empty guidance."""
    ctx = get_signal_context("hiring_intelligence")
    assert ctx, "hiring_intelligence guidance should be loaded from MD"
    assert "HOOKS THAT WORK" in ctx.upper() or "Hooks that work" in ctx


def test_stubs_are_not_loaded():
    """Signal stubs with TODO placeholders should not be loaded into the context map."""
    loaded = list_loaded_signals()
    # If a stub got loaded, its first paragraph would start with "(TODO" — that's the filter
    for slug in loaded:
        guidance = get_signal_context(slug)
        first_para = guidance.split("\n\n")[0]
        assert "(TODO" not in first_para, f"{slug} appears to be a stub but got loaded"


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
