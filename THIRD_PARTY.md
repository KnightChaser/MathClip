# Third-party resources

- Pix2Text MFR 1.5 model and tokenizer: [Breezedeus model card](https://huggingface.co/breezedeus/pix2text-mfr-1.5), marked MIT. Files and hashes are recorded in `vendor-lock.json`.
- KaTeX 0.16.28: [upstream source](https://github.com/KaTeX/KaTeX/tree/v0.16.28), MIT. Its upstream license is bundled with the renderer.
- Python packages and versions are recorded in `uv.lock`. The prototype is built with PySide6 and Qt WebEngine, ONNX Runtime, Pillow, NumPy, and tokenizers. Review the final redistribution notices and the Qt LGPL library replacement requirements before publishing a binary.
