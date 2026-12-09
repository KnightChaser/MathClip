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


_ENV_TOKEN = re.compile(
    r"\\begin\s*\{(?:array|tabular)\}(?:\s*\[[^\]]*\])?(?:\s*\{[^}]*\})?"
    r"|\\begin\s*\{[^}]+\}(?:\s*\[[^\]]*\])?"
    r"|\\end\s*\{[^}]+\}"
    r"|\\\\"
)
_TEXT_CMD = re.compile(r"\\(?:text|textrm|textnormal)\s*\{[^{}]*\}")


def _tidy_math_segment(segment: str) -> str:
    segment = re.sub(r"(\\[A-Za-z]+)\s+\{", r"\1{", segment)
    segment = re.sub(r"\s*([_^])\s*", r"\1", segment)
    segment = re.sub(r"\{\s+", "{", segment)
    segment = re.sub(r"\s+\}", "}", segment)
    segment = re.sub(r"\}\s+\{", "}{", segment)
    segment = re.sub(r"\(\s+", "(", segment)
    segment = re.sub(r"\s+\)", ")", segment)
    return segment


def tidy_math_spacing(latex: str) -> str:
    """Tighten redundant token spaces in math mode without altering text commands."""
    parts: list[str] = []
    pos = 0
    for match in _TEXT_CMD.finditer(latex):
        if match.start() > pos:
            parts.append(_tidy_math_segment(latex[pos : match.start()]))
        parts.append(match.group(0))
        pos = match.end()
    if pos < len(latex):
        parts.append(_tidy_math_segment(latex[pos:]))
    return "".join(parts)


def format_latex_multiline(latex: str) -> str:
    """Format multi-line LaTeX environments with line breaks and 2-space indentation."""
    text = tidy_math_spacing(latex.strip())
    if not text or ("\\begin" not in text and "\\\\" not in text):
        return text

    tokens = _ENV_TOKEN.finditer(text)
    lines: list[str] = []
    indent = 0
    pos = 0

    def emit(segment: str, level: int) -> None:
        cleaned = segment.strip()
        if cleaned:
            lines.append(f"{'  ' * max(0, level)}{cleaned}")

    for match in tokens:
        before = text[pos : match.start()]
        tok = match.group(0)
        if tok.startswith("\\begin"):
            emit(before, indent)
            emit(tok, indent)
            indent += 1
        elif tok.startswith("\\end"):
            emit(before, indent)
            indent = max(0, indent - 1)
            emit(tok, indent)
        else:
            emit(f"{before.rstrip()} \\\\", indent)
        pos = match.end()

    emit(text[pos:], indent)
    return "\n".join(lines) if lines else text
