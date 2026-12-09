"""Local Pix2Text MFR 1.5 inference using the pinned ONNX exports."""

import json
from pathlib import Path

from ..latex import normalize_ocr_text
from .base import vendor_path

DEFAULT_MODEL_ID = "pix2text-mfr-1.5"


class Pix2TextEngine:
    """Load once per process and run sequentially on the OCR worker."""

    model_id = DEFAULT_MODEL_ID

    def __init__(self, model_dir: Path | None = None):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        root = model_dir or vendor_path("pix")
        options = ort.SessionOptions()
        options.intra_op_num_threads = 4
        options.inter_op_num_threads = 1
        provider = ["CPUExecutionProvider"]
        self._encoder = ort.InferenceSession(
            str(root / "encoder_model.onnx"),
            options,
            providers=provider,
        )
        self._decoder = ort.InferenceSession(
            str(root / "decoder_model.onnx"),
            options,
            providers=provider,
        )
        self._tokenizer = Tokenizer.from_file(str(root / "tokenizer.json"))
        generation = json.loads((root / "generation_config.json").read_text("utf-8"))
        self._start = generation["decoder_start_token_id"]
        self._end = generation["eos_token_id"]
        self._limit = 256

    def recognize(self, image) -> str:
        import numpy as np
        from PIL import Image

        if self._encoder is None or self._decoder is None or self._tokenizer is None:
            raise RuntimeError("Pix2TextEngine has been closed.")

        resized = image.convert("RGB").resize((384, 384), Image.Resampling.BICUBIC)
        pixels = np.asarray(resized, dtype=np.float32).transpose(2, 0, 1)[None]
        hidden = self._encoder.run(None, {"pixel_values": pixels / 127.5 - 1})[0]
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
                latex = self._tokenizer.decode(tokens[1:], skip_special_tokens=True)
                if latex := latex.strip():
                    return normalize_ocr_text(latex)
                raise ValueError("The model returned an empty formula.")
            tokens.append(token)
        raise ValueError("The formula exceeded the transcription length limit.")

    def close(self) -> None:
        self._encoder = None
        self._decoder = None
        self._tokenizer = None
