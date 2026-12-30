import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from PIL import Image

from mathclip.ocr.pp_formulanet import (
    PPFormulaNetEngine,
    decode_pp_formulanet_tokens,
    load_pp_formulanet_vocab,
    preprocess_pp_formulanet,
)


class _FakeSession:
    def __init__(self, token_ids):
        self._token_ids = token_ids
        self.last_tensor = None

    def get_inputs(self):
        return [SimpleNamespace(name="encoder/image")]

    def run(self, _outputs, feeds):
        self.last_tensor = feeds["encoder/image"]
        return [np.asarray([self._token_ids], dtype=np.int64)]


class PPFormulaNetTests(unittest.TestCase):
    def test_load_vocab_parses_added_tokens_and_vocab(self):
        yml = """\
PostProcess:
  name: UniMERNetDecode
  character_dict:
    fast_tokenizer_file:
      added_tokens:
      - content: <s>
        id: 0
        special: true
      - content: </s>
        id: 2
        special: true
      model:
        vocab:
          'x': 10
          'Ġ+': 11
          '▁y': 12
"""
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "PP-FormulaNet_plus-M_inference.yml"
            cfg.write_text(yml, "utf-8")
            vocab = load_pp_formulanet_vocab(cfg)
            self.assertEqual(vocab[0], "<s>")
            self.assertEqual(vocab[2], "</s>")
            self.assertEqual(vocab[10], "x")
            self.assertEqual(vocab[11], "Ġ+")
            self.assertEqual(vocab[12], "▁y")

            decoded = decode_pp_formulanet_tokens([0, 10, 11, 12, 2, 10], vocab)
            self.assertEqual(decoded, "x + y")

    def test_load_vocab_preserves_utf8_in_double_quoted_scalars(self):
        yml = """\
PostProcess:
  character_dict:
    fast_tokenizer_file:
      model:
        vocab:
          "▁α": 20
          "Ġ\\\\frac": 21
          "\\x20": 22
"""
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "PP-FormulaNet_plus-M_inference.yml"
            cfg.write_text(yml, "utf-8")
            vocab = load_pp_formulanet_vocab(cfg)
            self.assertEqual(vocab[20], "▁α")
            self.assertEqual(vocab[21], "Ġ\\frac")
            self.assertEqual(vocab[22], " ")

    def test_preprocess_shape_and_dtype(self):
        tensor = preprocess_pp_formulanet(Image.new("RGB", (120, 40), (255, 255, 255)))
        self.assertEqual(tensor.shape, (1, 1, 384, 384))
        self.assertEqual(tensor.dtype, np.float32)

    def test_engine_recognize_and_close(self):
        engine = PPFormulaNetEngine.__new__(PPFormulaNetEngine)
        engine._session = _FakeSession([0, 10, 11, 12, 2])
        engine._input_name = "encoder/image"
        engine._vocab = {0: "<s>", 2: "</s>", 10: "x", 11: "Ġ=", 12: "▁1"}

        result = engine.recognize(Image.new("RGB", (64, 32), (255, 255, 255)))
        self.assertEqual(result, "x = 1")
        self.assertEqual(engine._session.last_tensor.shape, (1, 1, 384, 384))

        engine.close()
        with self.assertRaises(RuntimeError):
            engine.recognize(Image.new("RGB", (64, 32)))
