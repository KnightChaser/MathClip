import unittest

import numpy as np
from PIL import Image

from mathclip.ocr.rapid_latex import RapidLaTeXOCREngine, preprocess_rapid_latex


class _FakeTokenizer:
    def decode(self, tokens, skip_special_tokens=True):
        return " ".join(f"tok{t}" for t in tokens)


class _FakeEncoder:
    def run(self, _outputs, _feeds):
        return [np.ones((1, 4, 8), dtype=np.float32)]


class _FakeDecoder:
    def __init__(self, script):
        self._script = script
        self._step = 0

    def run(self, _outputs, feeds):
        next_token = self._script[self._step]
        self._step += 1
        seq_len = feeds["x"].shape[1]
        logits = np.full((1, seq_len, 16), -10.0, dtype=np.float32)
        logits[0, -1, next_token] = 10.0
        return [logits]


class RapidLaTeXTests(unittest.TestCase):
    def test_preprocess_dimensions_are_divisible_by_32(self):
        tensor = preprocess_rapid_latex(Image.new("RGB", (75, 41), (255, 255, 255)))
        self.assertEqual(tensor.dtype, np.float32)
        self.assertEqual(tensor.shape[0], 1)
        self.assertEqual(tensor.shape[1], 1)
        self.assertEqual(tensor.shape[2] % 32, 0)
        self.assertEqual(tensor.shape[3] % 32, 0)

    def test_recognize_and_close(self):
        engine = RapidLaTeXOCREngine.__new__(RapidLaTeXOCREngine)
        engine._encoder = _FakeEncoder()
        engine._decoder = _FakeDecoder([5, 6, 2])
        engine._resizer = None
        engine._tokenizer = _FakeTokenizer()

        result = engine.recognize(Image.new("RGB", (64, 32), (255, 255, 255)))
        self.assertEqual(result, "tok5 tok6")

        engine.close()
        with self.assertRaises(RuntimeError):
            engine.recognize(Image.new("RGB", (64, 32)))
