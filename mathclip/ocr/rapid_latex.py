"""Optional RapidLaTeXOCR ONNX inference engine."""

import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from .base import vendor_path

RAPID_LATEX_MODEL_ID = "rapid-latex-ocr"
_MAX_DIMENSIONS = (672, 192)
_MIN_DIMENSIONS = (32, 32)
_MEAN = 0.7931
_STD = 0.1738
_BOS_TOKEN = 1
_EOS_TOKEN = 2
_MAX_SEQ_LEN = 512


def _pad_to_multiple(image: Image.Image, multiple: int = 32) -> Image.Image:
    width = max(
        _MIN_DIMENSIONS[0], ((image.width + multiple - 1) // multiple) * multiple
    )
    height = max(
        _MIN_DIMENSIONS[1], ((image.height + multiple - 1) // multiple) * multiple
    )
    width = min(width, _MAX_DIMENSIONS[0])
    height = min(height, _MAX_DIMENSIONS[1])
    if image.width > width or image.height > height:
        image = ImageOps.contain(image, (width, height), Image.Resampling.BILINEAR)
    canvas = Image.new("L", (width, height), 255)
    canvas.paste(image, (0, 0))
    return canvas


def preprocess_rapid_latex(image: Image.Image) -> np.ndarray:
    """Convert to grayscale, pad/resize to multiples of 32, and normalize."""
    gray = ImageOps.grayscale(image)
    padded = _pad_to_multiple(gray, 32)
    pixels = (np.asarray(padded, dtype=np.float32) / 255.0 - _MEAN) / _STD
    return pixels[None, None, :, :]


def _post_process_latex(text: str) -> str:
    text = text.replace("Ġ", " ").strip()
    text = re.sub(r"\s+", " ", text)
    return text.strip()


class RapidLaTeXOCREngine:
    """ONNX Runtime engine for optional RapidLaTeXOCR."""

    model_id = RAPID_LATEX_MODEL_ID

    def __init__(self, model_dir: Path | None = None) -> None:
        import onnxruntime as ort
        from tokenizers import Tokenizer

        root = model_dir or vendor_path("rapid_latex_ocr")
        options = ort.SessionOptions()
        options.intra_op_num_threads = 4
        options.inter_op_num_threads = 1
        provider = ["CPUExecutionProvider"]
        self._encoder = ort.InferenceSession(
            str(root / "encoder.onnx"), options, providers=provider
        )
        self._decoder = ort.InferenceSession(
            str(root / "decoder.onnx"), options, providers=provider
        )
        resizer_path = root / "image_resizer.onnx"
        self._resizer = (
            ort.InferenceSession(str(resizer_path), options, providers=provider)
            if resizer_path.is_file()
            else None
        )
        self._tokenizer = Tokenizer.from_file(str(root / "tokenizer.json"))

    def recognize(self, image: Image.Image) -> str:
        if self._encoder is None or self._decoder is None or self._tokenizer is None:
            raise RuntimeError("RapidLaTeXOCREngine has been closed.")

        tensor = preprocess_rapid_latex(image)
        context = self._encoder.run(None, {"input": tensor})[0]
        tokens = [_BOS_TOKEN]

        for _ in range(_MAX_SEQ_LEN):
            x = np.asarray([tokens], dtype=np.int64)
            mask = np.ones_like(x, dtype=bool)
            logits = self._decoder.run(
                None, {"x": x, "mask": mask, "context": context}
            )[0]
            next_token = int(logits[0, -1].argmax())
            if next_token == _EOS_TOKEN:
                latex = self._tokenizer.decode(tokens[1:], skip_special_tokens=True)
                if latex := _post_process_latex(latex):
                    return latex
                raise ValueError("The model returned an empty formula.")
            tokens.append(next_token)

        raise ValueError("The formula exceeded the transcription length limit.")

    def close(self) -> None:
        self._encoder = None
        self._decoder = None
        self._resizer = None
        self._tokenizer = None
