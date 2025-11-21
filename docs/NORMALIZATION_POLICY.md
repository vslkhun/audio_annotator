# Normalization Policy

MeiteiAnnotator applies comprehensive text normalization to ensure consistency and quality in transcriptions.

## Overview

The normalization process transforms raw transcription text into a standardized format suitable for downstream processing, analysis, and training of speech recognition models.

## Normalization Steps

### 1. Unicode Normalization (NFC)

All text is normalized to Unicode Normalization Form C (NFC), which:
- Ensures consistent representation of composed characters
- Converts combining character sequences to precomposed forms where available
- Example: `cafe\u0301` → `café`

### 2. Punctuation Mapping

Standard punctuation marks are mapped to consistent forms:
- `…` → `...` (ellipsis to three dots)
- `–` → `-` (en dash to hyphen)
- `—` → `-` (em dash to hyphen)
- `"` → `"` (left double quote)
- `"` → `"` (right double quote)
- `'` → `'` (left single quote)
- `'` → `'` (right single quote)
- `„` → `"` (low double quote)
- `‚` → `'` (low single quote)

### 3. Zero-Width Character Removal

Zero-width characters that can cause issues are removed:
- Zero-width space (`\u200b`)
- Zero-width non-joiner (`\u200c`)
- Zero-width joiner (`\u200d`)
- Word joiner (`\u2060`)
- Zero-width no-break space (`\ufeff`)

### 4. Whitespace Collapse

- Multiple consecutive spaces/tabs are collapsed to a single space
- Multiple consecutive newlines are collapsed to double newline
- Trailing whitespace on lines is removed
- Leading/trailing whitespace of the entire text is trimmed

### 5. Tag Preservation

When enabled (default), XML/HTML-like tags are preserved during normalization:
- Example: `<tag>text</tag>` → preserved as-is
- Useful for metadata and special annotations
- Can be disabled for plain text normalization

## Implementation Details

The normalization is implemented in `src/meitei_annotator/core/normalization.py` using the `Normalizer` class.

### Usage

```python
from src.meitei_annotator.core.normalization import get_normalizer

normalizer = get_normalizer()
raw_text = "Hello    World…"
normalized = normalizer.normalize(raw_text)
# Result: "Hello World..."
```

### Preview and Diff

The normalizer provides a preview function that shows the difference between raw and normalized text:

```python
normalized, diff = normalizer.preview(raw_text)
# Returns (normalized_text, diff_dict)
# diff_dict contains information about changes
```

## Rationale

This normalization policy:
1. **Ensures consistency**: All transcriptions follow the same format
2. **Reduces errors**: Eliminates common issues with Unicode and whitespace
3. **Improves compatibility**: Works with various downstream tools and models
4. **Preserves meaning**: Tag preservation allows for rich annotations

## Language-Specific Considerations

For Meitei/Manipuri and other languages:
- NFC normalization ensures proper handling of combining diacritics
- Zero-width characters are especially problematic in script-based languages
- Tag preservation allows for linguistic annotations (e.g., `<pause>`, `<noise>`)

## Customization

The normalization rules can be extended by modifying the `Normalizer` class:
- Add more punctuation mappings to `PUNCTUATION_MAP`
- Adjust whitespace collapse rules
- Add language-specific normalization steps

## Future Enhancements

Potential future improvements:
- Language-specific normalization rules
- Configurable normalization pipeline
- Preset normalization profiles (strict, lenient, etc.)
- Integration with external normalization libraries

