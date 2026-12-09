"""LaTeX normalization, math-mode spacing cleanup, and multi-line formatting."""

import re

# Matches `\mathrm{...}` prose candidates while skipping other LaTeX commands,
# escaped characters, and `%` line comments so we never rewrite math tokens.
_ROMAN_TEXT: re.Pattern[str] = re.compile(
    r"\\mathrm\s*\{(?P<text>[a-z~\s]+)\}|\\[a-zA-Z]+|\\[\s\S]|%[^\r\n]*"
)
# Require at least two lowercase alphabetic words (>= 2 chars each) so math
# identifiers like `\mathrm{d}x` or `\mathrm{Re}` are left untouched.
_PHRASE: re.Pattern[str] = re.compile(r"[a-z]{2,}(?: [a-z]{2,})+")

# Matches environment boundaries and row breaks for multi-line indentation.
# Note: Only `array` and `tabular` take a mandatory `{cols}` argument after
# `\begin{...}`; other environments (e.g. `matrix`, `aligned`) may start
# immediately with a `{...}` math group, which must NOT be consumed here.
_ENV_TOKEN: re.Pattern[str] = re.compile(
    r"\\begin\s*\{(?:array|tabular)\}(?:\s*\[[^\]]*\])?(?:\s*\{[^}]*\})?"
    r"|\\begin\s*\{[^}]+\}(?:\s*\[[^\]]*\])?"
    r"|\\end\s*\{[^}]+\}"
    r"|\\\\"
)

# Matches text-mode commands whose internal whitespace is significant prose.
_TEXT_CMD: re.Pattern[str] = re.compile(r"\\(?:text|textrm|textnormal)\s*\{[^{}]*\}")


def normalize_ocr_text(latex: str) -> str:
    """Turn explicitly spaced, lowercase prose from OCR into amsmath `\\text{...}`.

    Pix2Text models often emit English prose inside `\\mathrm{ ~ i s ~ o p e n ~ }`,
    using spaces between letters and `~` between words. This converts unambiguous
    multi-word lowercase phrases into `\\text{ is open }` without altering math
    symbols or `\\mathrm{d}x`-style operators.
    """

    def replace(match: re.Match[str]) -> str:
        body: str | None = match["text"]
        if body is None:
            return match[0]

        # Pix2Text splits letters with ordinary spaces and marks word gaps with ~.
        parts: list[str] = body.split("~")
        if len(parts) < 4 or parts[0].strip() or parts[-1].strip():
            return match[0]

        phrase: str = " ".join("".join(part.split()) for part in parts[1:-1])
        if not _PHRASE.fullmatch(phrase):
            return match[0]

        return rf"\text{{ {phrase} }}"

    return _ROMAN_TEXT.sub(replace, latex)


def _tidy_math_segment(segment: str) -> str:
    """Tighten redundant token spaces inside a pure math-mode segment.

    Preserves spaces between a LaTeX command and a following letter (e.g.
    `\\partial f`, `\\in \\mathbb`) so commands never merge into invalid tokens.
    """
    # `\frac { a }` -> `\frac{ a }`, `\mathbf { x }` -> `\mathbf{ x }`
    segment = re.sub(r"(\\[A-Za-z]+)\s+\{", r"\1{", segment)
    # `J _ { f }` -> `J_{ f }`, `R ^ { m }` -> `R^{ m }`
    segment = re.sub(r"\s*([_^])\s*", r"\1", segment)
    # Remove spaces immediately inside braces: `{ x }` -> `{x}`
    segment = re.sub(r"\{\s+", "{", segment)
    segment = re.sub(r"\s+\}", "}", segment)
    # Join adjacent braced arguments: `}{` (e.g. `\frac{a}{b}`)
    segment = re.sub(r"\}\s+\{", "}{", segment)
    # Remove spaces immediately inside parentheses: `( x )` -> `(x)`
    segment = re.sub(r"\(\s+", "(", segment)
    segment = re.sub(r"\s+\)", ")", segment)
    return segment


def tidy_math_spacing(latex: str) -> str:
    """Tighten redundant token spaces in math mode without altering text commands.

    Example:
        `J _ { f } ( \\mathbf { x } ) \\text{ is open }`
        -> `J_{f} (\\mathbf{x}) \\text{ is open }`
    """
    parts: list[str] = []
    pos: int = 0
    for match in _TEXT_CMD.finditer(latex):
        if match.start() > pos:
            parts.append(_tidy_math_segment(latex[pos : match.start()]))
        # Keep `\text{...}` prose verbatim.
        parts.append(match.group(0))
        pos = match.end()
    if pos < len(latex):
        parts.append(_tidy_math_segment(latex[pos:]))
    return "".join(parts)


def format_latex_multiline(latex: str) -> str:
    """Format multi-line LaTeX environments with line breaks and 2-space indentation.

    Applies `tidy_math_spacing()` first, then breaks lines around `\\begin{...}`,
    `\\\\`, and `\\end{...}` when an environment or explicit row break is present.
    Single-line expressions without environments or `\\\\` are returned tidied on
    one line.
    """
    text: str = tidy_math_spacing(latex.strip())
    if not text or ("\\begin" not in text and "\\\\" not in text):
        return text

    tokens = _ENV_TOKEN.finditer(text)
    lines: list[str] = []
    indent: int = 0
    pos: int = 0

    def emit(segment: str, level: int) -> None:
        cleaned: str = segment.strip()
        if cleaned:
            lines.append(f"{'  ' * max(0, level)}{cleaned}")

    for match in tokens:
        before: str = text[pos : match.start()]
        tok: str = match.group(0)
        if tok.startswith("\\begin"):
            emit(before, indent)
            emit(tok, indent)
            indent += 1
        elif tok.startswith("\\end"):
            emit(before, indent)
            indent = max(0, indent - 1)
            emit(tok, indent)
        else:
            # Row separator `\\`: keep it at the end of the current row.
            emit(f"{before.rstrip()} \\\\", indent)
        pos = match.end()

    emit(text[pos:], indent)
    return "\n".join(lines) if lines else text
