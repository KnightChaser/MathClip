import unittest
from types import SimpleNamespace

import numpy as np
from PIL import Image

from mathclip.ocr.pix2text_cached import Pix2TextCachedEngine


class _FakeTokenizer:
    def decode(self, tokens, skip_special_tokens=True):
        return " ".join(f"t{t}" for t in tokens)


class _FakeEncoder:
    def run(self, _outputs, _feeds):
        return [np.ones((1, 4, 8), dtype=np.float32)]


class _FakeDecoder:
    def __init__(self, script):
        self._script = script
        self.calls = []

    def get_inputs(self):
        return [
            SimpleNamespace(name="input_ids", shape=["batch", "seq"]),
            SimpleNamespace(name="encoder_hidden_states", shape=["batch", "enc", 8]),
            SimpleNamespace(
                name="past_key_values.0.decoder.key", shape=["batch", 2, "seq", 4]
            ),
            SimpleNamespace(
                name="past_key_values.0.encoder.key", shape=["batch", 2, "enc", 4]
            ),
            SimpleNamespace(name="use_cache_branch", shape=[1]),
        ]

    def get_outputs(self):
        return [
            SimpleNamespace(name="logits"),
            SimpleNamespace(name="present.0.decoder.key"),
            SimpleNamespace(name="present.0.encoder.key"),
        ]

    def run(self, _outputs, feeds):
        step = len(self.calls)
        self.calls.append(
            {
                "use_cache": bool(feeds["use_cache_branch"][0]),
                "input_id": int(feeds["input_ids"][0, 0]),
                "dec_len": feeds["past_key_values.0.decoder.key"].shape[2],
                "enc_len": feeds["past_key_values.0.encoder.key"].shape[2],
            }
        )
        next_token = self._script[step]
        logits = np.full((1, 1, 16), -10.0, dtype=np.float32)
        logits[0, 0, next_token] = 10.0
        dec_present = np.ones((1, 2, step + 1, 4), dtype=np.float32)
        enc_present = (
            np.full((1, 2, 4, 4), 7.0, dtype=np.float32)
            if step == 0
            else np.zeros((1, 2, 0, 4), dtype=np.float32)
        )
        return [logits, dec_present, enc_present]


def _make_engine(script):
    engine = Pix2TextCachedEngine.__new__(Pix2TextCachedEngine)
    engine._encoder = _FakeEncoder()
    engine._decoder = _FakeDecoder(script)
    engine._tokenizer = _FakeTokenizer()
    engine._start = 1
    engine._end = 2
    engine._limit = 16
    engine._past_specs = [
        ("past_key_values.0.decoder.key", (0, 2, 0, 4)),
        ("past_key_values.0.encoder.key", (0, 2, 0, 4)),
    ]
    engine._present_names = [
        "present.0.decoder.key",
        "present.0.encoder.key",
    ]
    return engine


class Pix2TextCachedTests(unittest.TestCase):
    def test_kv_cache_branch_and_encoder_cache_preservation(self):
        engine = _make_engine([5, 6, 2])
        result = engine.recognize(Image.new("RGB", (32, 32)))
        self.assertEqual(result, "t5 t6")

        calls = engine._decoder.calls
        self.assertEqual(len(calls), 3)
        self.assertEqual(
            calls[0],
            {"use_cache": False, "input_id": 1, "dec_len": 0, "enc_len": 0},
        )
        self.assertEqual(
            calls[1],
            {"use_cache": True, "input_id": 5, "dec_len": 1, "enc_len": 4},
        )
        self.assertEqual(
            calls[2],
            {"use_cache": True, "input_id": 6, "dec_len": 2, "enc_len": 4},
        )

    def test_independent_requests_reset_kv_cache(self):
        engine = _make_engine([5, 2, 7, 2])
        first = engine.recognize(Image.new("RGB", (16, 16)))
        second = engine.recognize(Image.new("RGB", (16, 16)))
        self.assertEqual(first, "t5")
        self.assertEqual(second, "t7")
        # Step 0 of the second request must start with empty caches again.
        self.assertEqual(
            engine._decoder.calls[2],
            {"use_cache": False, "input_id": 1, "dec_len": 0, "enc_len": 0},
        )

    def test_close_releases_sessions(self):
        engine = _make_engine([5, 2])
        engine.close()
        with self.assertRaises(RuntimeError):
            engine.recognize(Image.new("RGB", (16, 16)))
