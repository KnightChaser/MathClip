"""Local Pix2Text MFR 1.5 inference using the KV-cached ONNX decoder."""

import json
from pathlib import Path

from ..latex import normalize_ocr_text
from .base import vendor_path

PIX2TEXT_CACHED_MODEL_ID = "pix2text-mfr-1.5-cached"


class Pix2TextCachedEngine:
    """Load once per process and run sequentially with per-request KV-cache."""

    model_id = PIX2TEXT_CACHED_MODEL_ID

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
            str(root / "decoder_model_merged.onnx"),
            options,
            providers=provider,
        )
        self._tokenizer = Tokenizer.from_file(str(root / "tokenizer.json"))
        generation = json.loads((root / "generation_config.json").read_text("utf-8"))
        self._start = generation["decoder_start_token_id"]
        self._end = generation["eos_token_id"]
        self._limit = 256

        self._past_specs = [
            (
                node.name,
                tuple(dim if isinstance(dim, int) else 0 for dim in node.shape),
            )
            for node in self._decoder.get_inputs()
            if node.name.startswith("past_key_values.")
        ]
        self._present_names = [
            node.name
            for node in self._decoder.get_outputs()
            if node.name.startswith("present.")
        ]

    def recognize(self, image) -> str:
        import numpy as np
        from PIL import Image

        if self._encoder is None or self._decoder is None or self._tokenizer is None:
            raise RuntimeError("Pix2TextCachedEngine has been closed.")

        resized = image.convert("RGB").resize((384, 384), Image.Resampling.BICUBIC)
        pixels = np.asarray(resized, dtype=np.float32).transpose(2, 0, 1)[None]
        hidden = self._encoder.run(None, {"pixel_values": pixels / 127.5 - 1})[0]

        cache = {
            name: np.zeros((1, shape[1], 0, shape[3]), dtype=np.float32)
            for name, shape in self._past_specs
        }
        tokens = [self._start]
        next_token = self._start

        for step in range(self._limit):
            feeds = {
                "input_ids": np.asarray([[next_token]], dtype=np.int64),
                "encoder_hidden_states": hidden,
                "use_cache_branch": np.asarray([step > 0], dtype=bool),
                **cache,
            }
            outputs = self._decoder.run(None, feeds)
            logits = outputs[0]
            next_token = int(logits[0, -1].argmax())
            if next_token == self._end:
                latex = self._tokenizer.decode(tokens[1:], skip_special_tokens=True)
                if latex := latex.strip():
                    return normalize_ocr_text(latex)
                raise ValueError("The model returned an empty formula.")
            tokens.append(next_token)

            for present_name, value in zip(
                self._present_names, outputs[1:], strict=True
            ):
                past_name = present_name.replace("present.", "past_key_values.", 1)
                # Optimum's merged decoder computes encoder KV states on step 0;
                # keep them unchanged on subsequent cached steps.
                if ".encoder." in past_name and step > 0:
                    continue
                cache[past_name] = value

        raise ValueError("The formula exceeded the transcription length limit.")

    def close(self) -> None:
        self._encoder = None
        self._decoder = None
        self._tokenizer = None
