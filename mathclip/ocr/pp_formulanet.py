"""Optional PP-FormulaNet_plus-M ONNX inference engine."""

import json
import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from .base import vendor_path

PP_FORMULANET_MODEL_ID = "pp-formulanet-plus-m"
_INPUT_SIZE = 384
_MEAN = 0.7931
_STD = 0.1738
_SPECIAL_TOKENS = {
    "<s>",
    "<pad>",
    "</s>",
    "<unk>",
    "[START_REF]",
    "[END_REF]",
    "[IMAGE]",
}


_YAML_ESCAPE = re.compile(
    r'\\(?:(["\\/bfnrt0])|x([0-9a-fA-F]{2})|u([0-9a-fA-F]{4})|U([0-9a-fA-F]{8}))'
)
_YAML_SIMPLE_ESCAPES = {
    '"': '"',
    "\\": "\\",
    "/": "/",
    "b": "\b",
    "f": "\f",
    "n": "\n",
    "r": "\r",
    "t": "\t",
    "0": "\0",
}


def _unquote_yaml_scalar(raw: str) -> str:
    text = raw.strip()
    if len(text) >= 2 and text[0] == "'" and text[-1] == "'":
        return text[1:-1].replace("''", "'")
    if len(text) >= 2 and text[0] == '"' and text[-1] == '"':
        try:
            decoded = json.loads(text)
            if isinstance(decoded, str):
                return decoded
        except ValueError:
            pass

        def _replace(match: re.Match[str]) -> str:
            if match.group(1) is not None:
                return _YAML_SIMPLE_ESCAPES[match.group(1)]
            codepoint = match.group(2) or match.group(3) or match.group(4)
            return chr(int(codepoint, 16))

        return _YAML_ESCAPE.sub(_replace, text[1:-1])
    return text


def load_pp_formulanet_vocab(config_path: Path) -> dict[int, str]:
    """Extract token_id -> token mapping from PP-FormulaNet_plus-M_inference.yml."""
    id_to_token: dict[int, str] = {}
    in_added = False
    in_vocab = False
    pending_content: str | None = None

    with config_path.open("r", encoding="utf-8") as stream:
        for line in stream:
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            indent = len(line) - len(line.lstrip(" "))

            if stripped == "added_tokens:":
                in_added = True
                in_vocab = False
                pending_content = None
                continue
            if stripped == "vocab:":
                in_vocab = True
                in_added = False
                pending_content = None
                continue
            if in_added and indent <= 4 and not stripped.startswith("-"):
                in_added = False
            if in_vocab and indent <= 6:
                break

            if in_added:
                if stripped.startswith("- content:"):
                    pending_content = _unquote_yaml_scalar(
                        stripped.removeprefix("- content:")
                    )
                elif stripped.startswith("id:") and pending_content is not None:
                    token_id = int(stripped.removeprefix("id:").strip())
                    id_to_token[token_id] = pending_content
                    pending_content = None
            elif in_vocab and ":" in stripped:
                key_part, val_part = stripped.rsplit(":", 1)
                val_text = val_part.strip()
                if val_text.isdigit():
                    id_to_token[int(val_text)] = _unquote_yaml_scalar(key_part)

    if not id_to_token:
        raise ValueError(f"No tokenizer vocabulary found in {config_path}")
    return id_to_token


def _crop_margins(gray: Image.Image) -> Image.Image:
    """Crop uniform outer margins using UniMERNet's normalized threshold (< 200)."""
    arr = np.asarray(gray, dtype=np.float32)
    if arr.size == 0:
        return gray
    mn, mx = float(arr.min()), float(arr.max())
    if mx == mn:
        return gray
    scaled = (arr - mn) / (mx - mn) * 255.0
    ys, xs = np.nonzero(scaled < 200.0)
    if ys.size == 0 or xs.size == 0:
        return gray
    return gray.crop(
        (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
    )


def preprocess_pp_formulanet(image: Image.Image) -> np.ndarray:
    """Crop margins, resize to 384x384, pad with raw black, and normalize."""
    gray = ImageOps.grayscale(image)
    cropped = _crop_margins(gray)
    contained = ImageOps.contain(
        cropped, (_INPUT_SIZE, _INPUT_SIZE), Image.Resampling.BICUBIC
    )
    canvas = Image.new("L", (_INPUT_SIZE, _INPUT_SIZE), 0)
    offset_x = (_INPUT_SIZE - contained.width) // 2
    offset_y = (_INPUT_SIZE - contained.height) // 2
    canvas.paste(contained, (offset_x, offset_y))
    pixels = (np.asarray(canvas, dtype=np.float32) / 255.0 - _MEAN) / _STD
    return pixels[None, None, :, :]


def decode_pp_formulanet_tokens(
    token_ids: list[int], id_to_token: dict[int, str]
) -> str:
    """Decode PP-FormulaNet token IDs into a LaTeX string."""
    pieces: list[str] = []
    for token_id in token_ids:
        token = id_to_token.get(int(token_id), "")
        if token == "</s>":
            break
        if not token or token in _SPECIAL_TOKENS:
            continue
        pieces.append(token.replace("Ġ", " ").replace("▁", " "))
    latex = "".join(pieces).strip()
    if not latex:
        raise ValueError("The model returned an empty formula.")
    return latex


class PPFormulaNetEngine:
    """ONNX Runtime engine for optional PP-FormulaNet_plus-M."""

    model_id = PP_FORMULANET_MODEL_ID

    def __init__(self, model_dir: Path | None = None) -> None:
        import onnxruntime as ort

        root = model_dir or vendor_path("pp_formulanet_plus_m")
        options = ort.SessionOptions()
        options.intra_op_num_threads = 4
        options.inter_op_num_threads = 1
        self._session = ort.InferenceSession(
            str(root / "PP-FormulaNet_plus-M.onnx"),
            options,
            providers=["CPUExecutionProvider"],
        )
        self._input_name = self._session.get_inputs()[0].name
        self._vocab = load_pp_formulanet_vocab(
            root / "PP-FormulaNet_plus-M_inference.yml"
        )

    def recognize(self, image: Image.Image) -> str:
        if self._session is None or self._vocab is None:
            raise RuntimeError("PPFormulaNetEngine has been closed.")
        tensor = preprocess_pp_formulanet(image)
        token_ids = self._session.run(None, {self._input_name: tensor})[0][0].tolist()
        return decode_pp_formulanet_tokens(token_ids, self._vocab)

    def close(self) -> None:
        self._session = None
        self._vocab = None
