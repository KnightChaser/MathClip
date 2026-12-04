"""Normalize text-like output from Pix2Text without changing math tokens."""

import re

_ROMAN_TEXT = re.compile(
    r"\\mathrm\s*\{(?P<text>[a-z~\s]+)\}|\\[a-zA-Z]+|\\[\s\S]|%[^\r\n]*"
)
_PHRASE = re.compile(r"[a-z]{2,}(?: [a-z]{2,})+")


def normalize_ocr_text(latex: str) -> str:
    """Turn explicitly spaced, lowercase prose from OCR into amsmath text."""

    def replace(match: re.Match[str]) -> str:
        body = match["text"]
        if body is None:
            return match[0]

        # Pix2Text splits letters with ordinary spaces and marks word gaps with ~.
        parts = body.split("~")
        if len(parts) < 4 or parts[0].strip() or parts[-1].strip():
            return match[0]

        phrase = " ".join("".join(part.split()) for part in parts[1:-1])
        if not _PHRASE.fullmatch(phrase):
            return match[0]

        return rf"\text{{ {phrase} }}"

    return _ROMAN_TEXT.sub(replace, latex)
