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


def _crop_margins(gray: Image.Image) -> Image.Image:
    arr = np.asarray(gray, dtype=np.uint8)
    if arr.size == 0:
        return gray
    border = np.concatenate(
        (arr[0, :], arr[-1, :], arr[1:-1, 0], arr[1:-1, -1]), axis=0
    )
    bg = int(np.median(border))
    diff = np.abs(arr.astype(np.int16) - bg)
    ys, xs = np.nonzero(diff >= 12)
    if ys.size == 0 or xs.size == 0:
        return gray
    return gray.crop(
        (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
    )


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


def _to_tensor(gray: Image.Image) -> np.ndarray:
    padded = _pad_to_multiple(gray, 32)
    pixels = (np.asarray(padded, dtype=np.float32) / 255.0 - _MEAN) / _STD
    return pixels[None, None, :, :]


def preprocess_rapid_latex(image: Image.Image) -> np.ndarray:
    """Convert to grayscale, crop, pad/resize to multiples of 32, and normalize."""
    gray = _crop_margins(ImageOps.grayscale(image))
    return _to_tensor(gray)


def _post_process_latex(text: str) -> str:
    text = text.replace("Ġ", " ").strip()
    text = re.sub(r"\\\s+([A-Za-z]+)", r"\\\1", text)
    text = re.sub(r"\\\s+([^A-Za-z\s])", r"\\\1", text)
    text = re.sub(r"\s*([_^])\s*", r"\1", text)
    text = re.sub(r"\{\s+", "{", text)
    text = re.sub(r"\s+\}", "}", text)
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

    def _prepare_tensor(self, image: Image.Image) -> np.ndarray:
        gray = _crop_margins(ImageOps.grayscale(image))
        if self._resizer is None:
            return _to_tensor(gray)

        current = _pad_to_multiple(gray, 32)
        for _ in range(5):
            tensor = _to_tensor(current)
            logits = self._resizer.run(None, {"input": tensor})[0]
            pred_w = max(
                _MIN_DIMENSIONS[0],
                min(_MAX_DIMENSIONS[0], (int(logits[0].argmax()) + 1) * 32),
            )
            if pred_w == current.width:
                break
            ratio = pred_w / max(1, gray.width)
            new_h = max(1, min(_MAX_DIMENSIONS[1], round(gray.height * ratio)))
            current = gray.resize((pred_w, new_h), Image.Resampling.BILINEAR)
        return _to_tensor(current)

    def recognize(self, image: Image.Image) -> str:
        if self._encoder is None or self._decoder is None or self._tokenizer is None:
            raise RuntimeError("RapidLaTeXOCREngine has been closed.")

        tensor = self._prepare_tensor(image)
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
