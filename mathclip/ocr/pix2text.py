"""Local Pix2Text MFR 1.5 inference using the pinned ONNX exports."""

import json
from pathlib import Path

from ..latex import normalize_ocr_text
from .base import create_cpu_session, vendor_path

DEFAULT_MODEL_ID = "pix2text-mfr-1.5"


class _Pix2TextBase:
    """Shared ONNX encoder/tokenizer lifecycle and preprocessing for Pix2Text."""

    _decoder_filename: str = "decoder_model.onnx"

    def __init__(self, model_dir: Path | None = None):
        from tokenizers import Tokenizer

        root = model_dir or vendor_path("pix")
        self._encoder = create_cpu_session(root / "encoder_model.onnx")
        self._decoder = create_cpu_session(root / self._decoder_filename)
        self._tokenizer = Tokenizer.from_file(str(root / "tokenizer.json"))
        generation = json.loads((root / "generation_config.json").read_text("utf-8"))
        self._start = generation["decoder_start_token_id"]
        self._end = generation["eos_token_id"]
        self._limit = 256

    def _ensure_open(self) -> None:
        if self._encoder is None or self._decoder is None or self._tokenizer is None:
            raise RuntimeError(f"{type(self).__name__} has been closed.")

    def _encode_image(self, image):
        import numpy as np
        from PIL import Image

        resized = image.convert("RGB").resize((384, 384), Image.Resampling.BICUBIC)
        pixels = np.asarray(resized, dtype=np.float32).transpose(2, 0, 1)[None]
        return self._encoder.run(None, {"pixel_values": pixels / 127.5 - 1})[0]

    def _decode_tokens(self, tokens: list[int]) -> str:
        latex = self._tokenizer.decode(tokens[1:], skip_special_tokens=True)
        if latex := latex.strip():
            return normalize_ocr_text(latex)
        raise ValueError("The model returned an empty formula.")

    def close(self) -> None:
        self._encoder = None
        self._decoder = None
        self._tokenizer = None


class Pix2TextEngine(_Pix2TextBase):
    """Load once per process and run sequentially on the OCR worker."""

    model_id = DEFAULT_MODEL_ID
    _decoder_filename = "decoder_model.onnx"

    def recognize(self, image) -> str:
        import numpy as np

        self._ensure_open()
        hidden = self._encode_image(image)
        tokens = [self._start]
        for _ in range(self._limit):
            logits = self._decoder.run(
                None,
                {
                    "input_ids": np.asarray([tokens], dtype=np.int64),
                    "encoder_hidden_states": hidden,
                },
            )[-1]
            token = int(logits[0, -1].argmax())
            if token == self._end:
                return self._decode_tokens(tokens)
            tokens.append(token)
        raise ValueError("The formula exceeded the transcription length limit.")
