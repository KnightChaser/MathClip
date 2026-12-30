"""Local Pix2Text MFR 1.5 inference using the KV-cached ONNX decoder."""

from pathlib import Path

from .pix2text import _Pix2TextBase

PIX2TEXT_CACHED_MODEL_ID = "pix2text-mfr-1.5-cached"


class Pix2TextCachedEngine(_Pix2TextBase):
    """Load once per process and run sequentially with per-request KV-cache."""

    model_id = PIX2TEXT_CACHED_MODEL_ID
    _decoder_filename = "decoder_model_merged.onnx"

    def __init__(self, model_dir: Path | None = None):
        super().__init__(model_dir)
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

        self._ensure_open()
        hidden = self._encode_image(image)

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
                return self._decode_tokens(tokens)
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
