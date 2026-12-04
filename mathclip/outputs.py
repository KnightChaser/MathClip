"""Clipboard formats for the current LaTeX source."""

import re
import unicodedata
from collections import deque
from dataclasses import dataclass
from enum import Enum, auto

_TOKEN = re.compile(r"\\[A-Za-z]+|\\[\s\S]|\s+|.", re.DOTALL)
_SYMBOLS = {
    **{
        rf"\{name}": value
        for name, value in zip(
            (
                "alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu "
                "xi pi rho sigma tau upsilon phi chi psi omega"
            ).split(),
            "αβγδεζηθικλμνξπρστυφχψω",
            strict=True,
        )
    },
    **{
        rf"\{name}": value
        for name, value in zip(
            "Gamma Delta Theta Lambda Xi Pi Sigma Upsilon Phi Psi Omega".split(),
            "ΓΔΘΛΞΠΣΥΦΨΩ",
            strict=True,
        )
    },
    r"\varepsilon": "ε",
    r"\epsilon": "ϵ",
    r"\vartheta": "ϑ",
    r"\varphi": "φ",
    r"\phi": "ϕ",
    r"\varpi": "ϖ",
    r"\varrho": "ϱ",
    r"\varsigma": "ς",
    r"\in": "∈",
    r"\notin": "∉",
    r"\ni": "∋",
    r"\subset": "⊂",
    r"\subseteq": "⊆",
    r"\supset": "⊃",
    r"\supseteq": "⊇",
    r"\nsubseteq": "⊈",
    r"\cap": "∩",
    r"\cup": "∪",
    r"\setminus": "∖",
    r"\emptyset": "∅",
    r"\varnothing": "∅",
    r"\forall": "∀",
    r"\exists": "∃",
    r"\nexists": "∄",
    r"\neg": "¬",
    r"\lnot": "¬",
    r"\land": "∧",
    r"\lor": "∨",
    r"\wedge": "∧",
    r"\vee": "∨",
    r"\to": "→",
    r"\rightarrow": "→",
    r"\leftarrow": "←",
    r"\leftrightarrow": "↔",
    r"\longrightarrow": "⟶",
    r"\mapsto": "↦",
    r"\Rightarrow": "⇒",
    r"\Leftarrow": "⇐",
    r"\Leftrightarrow": "⇔",
    r"\Longleftrightarrow": "⟺",
    r"\iff": "⟺",
    r"\implies": "⟹",
    r"\neq": "≠",
    r"\ne": "≠",
    r"\equiv": "≡",
    r"\approx": "≈",
    r"\sim": "∼",
    r"\le": "≤",
    r"\leq": "≤",
    r"\ge": "≥",
    r"\geq": "≥",
    r"\propto": "∝",
    r"\times": "×",
    r"\cdot": "·",
    r"\div": "÷",
    r"\pm": "±",
    r"\mp": "∓",
    r"\partial": "∂",
    r"\nabla": "∇",
    r"\infty": "∞",
    r"\aleph": "ℵ",
    r"\sum": "∑",
    r"\prod": "∏",
    r"\int": "∫",
    r"\iint": "∬",
    r"\oint": "∮",
    r"\bigcap": "⋂",
    r"\bigcup": "⋃",
    r"\mid": "∣",
    r"\vert": "|",
    r"\Vert": "‖",
    r"\|": "‖",
    r"\langle": "⟨",
    r"\rangle": "⟩",
    r"\lfloor": "⌊",
    r"\rfloor": "⌋",
    r"\lceil": "⌈",
    r"\rceil": "⌉",
    r"\ldots": "…",
    r"\dots": "…",
    r"\cdots": "⋯",
    r"\prime": "′",
    "~": " ",
}
_SPACING = {
    r"\,": " ",
    r"\;": " ",
    r"\:": " ",
    r"\ ": " ",
    r"\!": "",
    r"\quad": " ",
    r"\qquad": "  ",
}
_ESCAPED = {f"\\{char}": char for char in "{}#%$&_"}
_DELIMITER = {"(": "(", ")": ")", "[": "[", "]": "]", "|": "|", ".": ""}
_DELIMITER.update(
    {
        token: _SYMBOLS[token]
        for token in (
            r"\langle",
            r"\rangle",
            r"\lfloor",
            r"\rfloor",
            r"\lceil",
            r"\rceil",
            r"\vert",
            r"\Vert",
            r"\|",
        )
    }
)
_DELIMITER.update({r"\{": "{", r"\}": "}"})
_SCRIPT = {
    "^": str.maketrans("0123456789+-=()ni", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿⁱ"),
    "_": str.maketrans("0123456789+-=()aeiox", "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₐₑᵢₒₓ"),
}
_BLACKBOARD = dict(
    zip(
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789",
        "𝔸𝔹ℂ𝔻𝔼𝔽𝔾ℍ𝕀𝕁𝕂𝕃𝕄ℕ𝕆ℙℚℝ𝕊𝕋𝕌𝕍𝕎𝕏𝕐ℤ𝟘𝟙𝟚𝟛𝟜𝟝𝟞𝟟𝟠𝟡",
        strict=True,
    )
)

_FRACTIONS = {r"\frac", r"\dfrac", r"\tfrac"}
_STYLE = {
    r"\mathrm",
    r"\mathbf",
    r"\mathit",
    r"\mathsf",
    r"\mathtt",
    r"\mathcal",
    r"\mathfrak",
    r"\operatorname",
}
_ACCENTS = {
    r"\overline": "overline",
    r"\bar": "bar",
    r"\hat": "hat",
    r"\widehat": "hat",
    r"\vec": "vec",
    r"\tilde": "tilde",
}


class UnicodeFidelity(Enum):
    EXACT = auto()
    APPROXIMATE = auto()
    UNSUPPORTED = auto()


@dataclass(frozen=True)
class UnicodeOutput:
    text: str
    fidelity: UnicodeFidelity
    warnings: tuple[str, ...] = ()


def to_markdown(latex: str, *, block: bool = False) -> str:
    """Wrap the review source as inline or display Markdown math."""
    return f"$$\n{latex}\n$$" if block else f"${latex}$"


def to_unicode(latex: str) -> UnicodeOutput:
    """Convert the supported math subset and report every kind of layout loss."""
    parser = _UnicodeParser(latex)
    try:
        text = parser.sequence().strip()
    except RecursionError:
        warning = "The LaTeX is too deeply nested to convert."
        return UnicodeOutput("", UnicodeFidelity.UNSUPPORTED, (warning,))
    except ValueError as error:
        return UnicodeOutput("", UnicodeFidelity.UNSUPPORTED, (str(error),))

    if not text:
        return UnicodeOutput("", UnicodeFidelity.UNSUPPORTED, ("No visible text.",))
    if parser.warnings:
        return UnicodeOutput(text, UnicodeFidelity.APPROXIMATE, tuple(parser.warnings))
    return UnicodeOutput(text, UnicodeFidelity.EXACT)


class _UnicodeParser:
    def __init__(self, source: str):
        self.tokens = deque(_TOKEN.findall(source))
        self.warnings: dict[str, None] = {}

    def next_token(self) -> str:
        while self.tokens:
            token = self.tokens.popleft()
            if not token.isspace():
                return token
        return ""

    def sequence(self, grouped: bool = False) -> str:
        parts = []
        while token := self.next_token():
            if token == "}":
                if grouped:
                    return "".join(parts)
                raise ValueError("There is an unmatched closing brace.")
            parts.append(self.atom(token))
        if grouped:
            raise ValueError("There is an unclosed LaTeX group.")
        return "".join(parts)

    def argument(self) -> str:
        token = self.next_token()
        if not token or token in "}^_":
            raise ValueError("A LaTeX command or script is missing its argument.")
        return self.atom(token)

    def text(self) -> str:
        if self.next_token() != "{":
            raise ValueError("A text command requires a braced argument.")
        parts = []
        while self.tokens:
            token = self.tokens.popleft()
            if token == "}":
                return "".join(parts)
            if token in _ESCAPED:
                parts.append(_ESCAPED[token])
            elif token in _SPACING:
                parts.append(_SPACING[token])
            elif token.startswith("\\") or token in "{$%&^_":
                raise ValueError("The text contains unsupported nested LaTeX.")
            else:
                parts.append(" " if token == "~" or token.isspace() else token)
        raise ValueError("There is an unclosed text group.")

    def atom(self, token: str) -> str:
        if token == "{":
            return self.sequence(grouped=True)
        if token in _SYMBOLS:
            return _SYMBOLS[token]
        if token in _SPACING:
            return _SPACING[token]
        if token in _ESCAPED:
            return _ESCAPED[token]
        if token in {
            "(",
            ")",
            "[",
            "]",
            ".",
            ",",
            ":",
            ";",
            "!",
            "?",
            "|",
            "=",
            "<",
            ">",
            "+",
            "-",
            "*",
            "/",
            "'",
            "~",
        }:
            return "−" if token == "-" else "′" if token == "'" else token
        if len(token) == 1 and (token.isalnum() or unicodedata.category(token) == "Sm"):
            return token
        if token in {r"\left", r"\right"}:
            delimiter = self.next_token()
            if delimiter in _DELIMITER:
                return _DELIMITER[delimiter]
            raise ValueError("A scalable delimiter is unsupported.")
        if token in {r"\text", r"\textrm", r"\textnormal"}:
            return self.text()
        if token == r"\mathbb":
            try:
                return "".join(_BLACKBOARD[char] for char in self.argument())
            except KeyError as error:
                raise ValueError(
                    "This blackboard-bold text has no Unicode equivalent."
                ) from error
        if token in _SCRIPT:
            self.warnings[
                "Superscripts and subscripts lose their two-dimensional layout."
            ] = None
            text = self.argument()
            translated = text.replace("−", "-").translate(_SCRIPT[token])
            if all(ord(char) in _SCRIPT[token] for char in text.replace("−", "-")):
                return translated
            return f"{token}({text})"
        if token in _FRACTIONS:
            self.warnings["Stacked fractions become slash notation."] = None
            numerator = self.argument()
            denominator = self.argument()
            return f"({numerator})/({denominator})"
        if token == r"\sqrt":
            while self.tokens and self.tokens[0].isspace():
                self.tokens.popleft()
            if self.tokens and self.tokens[0] == "[":
                raise ValueError("Indexed roots are unsupported.")
            self.warnings["The radical bar becomes parentheses."] = None
            return f"√({self.argument()})"
        if token in _ACCENTS:
            self.warnings["Accents and bars become named annotations."] = None
            return f"{_ACCENTS[token]}({self.argument()})"
        if token == r"\boxed":
            self.warnings["The box around the formula is omitted."] = None
            return self.argument()
        if token in _STYLE:
            self.warnings["Math font or operator styling is omitted."] = None
            return self.argument()
        raise ValueError(f"Unsupported LaTeX construct: {token}")
