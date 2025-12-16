"""Text normalization for MeiteiAnnotator."""

#----------------------- Normalization utilities -------------------------------------#
#                                                                                     #
#   Normalizer                                                                        #
#          normalize(text: str, preserve_tags: bool = True)->str                      #
#          get_diff(raw: str, normalized: str)->Dict[str, any]                        #
#          preview(text: str, preserve_tags: bool = True)->Tuple[str, Dict[str, any]] #
#   get_normalizer()->Normalizer                                                      #
#-------------------------------------------------------------------------------------#

import re
import unicodedata
from typing import Tuple, Dict


class Normalizer:
    """Handles text normalization including NFC, punctuation mapping, etc."""

    # Punctuation mapping (can be extended for language-specific needs)
    PUNCTUATION_MAP = {
        "…": "...",
        "–": "-",
        "—": "-",
        """: '"',
        """: '"',
        "'": "'",
        "'": "'",
        "„": '"',
        "‚": "'",
    }

    # Zero-width characters to remove
    ZERO_WIDTH_CHARS = [
        "\u200b",  # Zero-width space
        "\u200c",  # Zero-width non-joiner
        "\u200d",  # Zero-width joiner
        "\u2060",  # Word joiner
        "\ufeff",  # Zero-width no-break space
    ]

    def __init__(self):
        """Initialize normalizer."""
        self.punct_pattern = re.compile(
            "|".join(re.escape(k) for k in self.PUNCTUATION_MAP.keys())
        )
        self.zw_pattern = re.compile("|".join(self.ZERO_WIDTH_CHARS))

    def normalize(self, text: str, preserve_tags: bool = True) -> str:
        """
        Normalize text using NFC normalization and cleaning rules.

        Args:
            text: Input text to normalize
            preserve_tags: If True, preserve XML/HTML-like tags

        Returns:
            Normalized text
        """
        if not text:
            return ""

        # Preserve tags if requested
        tags = {}
        if preserve_tags:
            tag_pattern = re.compile(r"<([^>]+)>")
            tag_counter = 0
            for match in tag_pattern.finditer(text):
                tag_id = f"__TAG_{tag_counter}__"
                tags[tag_id] = match.group(0)
                text = text.replace(match.group(0), tag_id)
                tag_counter += 1

        # Apply NFC normalization
        text = unicodedata.normalize("NFC", text)

        # Map punctuation
        text = self.punct_pattern.sub(
            lambda m: self.PUNCTUATION_MAP.get(m.group(0), m.group(0)), text
        )

        # Remove zero-width characters
        text = self.zw_pattern.sub("", text)

        # Collapse whitespace
        text = re.sub(r"[ \t]+", " ", text)  # Multiple spaces/tabs to single space
        text = re.sub(r"\n\s*\n", "\n\n", text)  # Multiple newlines to double newline
        text = re.sub(r"[ \t]+$", "", text, flags=re.MULTILINE)  # Trailing whitespace

        # Restore tags
        if preserve_tags:
            for tag_id, tag_content in tags.items():
                text = text.replace(tag_id, tag_content)

        # Strip leading/trailing whitespace
        return text.strip()

    def get_diff(self, raw: str, normalized: str) -> Dict[str, any]:
        """
        Get a diff representation showing changes between raw and normalized text.

        Args:
            raw: Original text
            normalized: Normalized text

        Returns:
            Dictionary with diff information
        """
        if raw == normalized:
            return {
                "changed": False,
                "raw": raw,
                "normalized": normalized,
                "changes": [],
            }

        # Simple character-by-character diff
        changes = []
        raw_chars = list(raw)
        norm_chars = list(normalized)
        i = 0
        j = 0

        while i < len(raw_chars) or j < len(norm_chars):
            if i >= len(raw_chars):
                changes.append({"type": "insert", "pos": i, "char": norm_chars[j]})
                j += 1
            elif j >= len(norm_chars):
                changes.append({"type": "delete", "pos": i, "char": raw_chars[i]})
                i += 1
            elif raw_chars[i] == norm_chars[j]:
                i += 1
                j += 1
            else:
                # Check if it's a substitution or insertion/deletion
                if i + 1 < len(raw_chars) and raw_chars[i + 1] == norm_chars[j]:
                    changes.append({"type": "delete", "pos": i, "char": raw_chars[i]})
                    i += 1
                elif j + 1 < len(norm_chars) and raw_chars[i] == norm_chars[j + 1]:
                    changes.append({"type": "insert", "pos": i, "char": norm_chars[j]})
                    j += 1
                else:
                    changes.append(
                        {
                            "type": "substitute",
                            "pos": i,
                            "from": raw_chars[i],
                            "to": norm_chars[j],
                        }
                    )
                    i += 1
                    j += 1

        return {
            "changed": True,
            "raw": raw,
            "normalized": normalized,
            "changes": changes,
        }

    def preview(self, text: str, preserve_tags: bool = True) -> Tuple[str, Dict[str, any]]:
        """
        Get normalized text and diff preview.

        Args:
            text: Input text
            preserve_tags: If True, preserve tags

        Returns:
            Tuple of (normalized_text, diff_dict)
        """
        normalized = self.normalize(text, preserve_tags=preserve_tags)
        diff = self.get_diff(text, normalized)
        return normalized, diff


# Global normalizer instance
_normalizer = None


def get_normalizer() -> Normalizer:
    """Get the global normalizer instance."""
    global _normalizer
    if _normalizer is None:
        _normalizer = Normalizer()
    return _normalizer

