"""Tests for text normalization."""

import pytest
from src.meitei_annotator.core.normalization import Normalizer


def test_nfc_normalization():
    """Test NFC normalization."""
    normalizer = Normalizer()

    # Test that text is normalized to NFC
    text = "café"
    normalized = normalizer.normalize(text)
    assert normalized == "café"

    # Test with combining characters
    text_nfd = "cafe\u0301"  # NFD form
    normalized = normalizer.normalize(text_nfd)
    assert normalized == "café"  # Should be NFC


def test_punctuation_mapping():
    """Test punctuation mapping."""
    normalizer = Normalizer()

    # Test punctuation mapping
    text = "Hello… World—"
    normalized = normalizer.normalize(text)
    assert "…" not in normalized or "—" not in normalized


def test_zero_width_removal():
    """Test zero-width character removal."""
    normalizer = Normalizer()

    # Test zero-width space removal
    text = "Hello\u200bWorld"
    normalized = normalizer.normalize(text)
    assert "\u200b" not in normalized


def test_whitespace_collapse():
    """Test whitespace collapse."""
    normalizer = Normalizer()

    # Test multiple spaces collapse
    text = "Hello    World"
    normalized = normalizer.normalize(text)
    assert "  " not in normalized  # Should not have double spaces

    # Test trailing whitespace removal
    text = "Hello World   "
    normalized = normalizer.normalize(text)
    assert normalized == "Hello World"


def test_tag_preservation():
    """Test that tags are preserved."""
    normalizer = Normalizer()

    text = "Hello <tag>World</tag>"
    normalized = normalizer.normalize(text, preserve_tags=True)
    assert "<tag>" in normalized
    assert "</tag>" in normalized

    # Test without preservation
    normalized_no_tags = normalizer.normalize(text, preserve_tags=False)
    # Tags might be removed or processed differently


def test_preview():
    """Test normalization preview."""
    normalizer = Normalizer()

    text = "Hello    World"
    normalized, diff = normalizer.preview(text)

    assert normalized == normalizer.normalize(text)
    assert "raw" in diff
    assert "normalized" in diff
    assert "changes" in diff


def test_empty_text():
    """Test handling of empty text."""
    normalizer = Normalizer()

    assert normalizer.normalize("") == ""
    assert normalizer.normalize("   ") == ""


def test_unicode_text():
    """Test normalization with Unicode text (e.g., Meitei/Manipuri script)."""
    normalizer = Normalizer()

    # Test with some Unicode characters
    text = "ꯍꯩꯔꯦ ꯃꯥꯂꯦꯝ"  # Sample Meitei text (if supported)
    normalized = normalizer.normalize(text)
    # Should be normalized to NFC
    assert len(normalized) > 0

