# Third-party resources

MathClip bundles Qt, PySide6 and Shiboken6 under the LGPL-3.0 terms.
Qt WebEngine and Qt PDF also include Chromium-derived components covered by
their own licenses, including LGPL-2.1 where applicable. Qt and its bindings
are copyright The Qt Company and their contributors. Keep the
`MathClip-third-party-notices.zip` asset with the executable. It contains
license texts and attribution notices for the bundled components.

## Corresponding source

| Bundled component | Upstream source |
| --- | --- |
| MathClip application code and packaging scripts | [GitHub source at the v0.1.2 tag](https://github.com/KnightChaser/MathClip/tree/v0.1.2) |
| Qt 6.12.1 | [Qt 6.12.1 source archive](https://download.qt.io/official_releases/qt/6.12/6.12.1/single/qt-everywhere-src-6.12.1.tar.xz) |
| PySide6 and Shiboken6 6.12.1, including the Python bindings for Qt WebEngine and Qt PDF | [Qt for Python 6.12.1 source archive](https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.12.1-src/pyside-setup-everywhere-src-6.12.1.tar.xz) |
| Qt WebEngine and Qt PDF 6.140.0 | [Qt WebEngine 6.140.0 source archive, including Chromium](https://download.qt.io/official_releases/qtwebengine/6.140/6.140.0/src/qtwebengine-everywhere-src-6.140.0.tar.xz) |
| PyInstaller 6.22.3 bootloader | [PyInstaller source at v6.22.3](https://github.com/pyinstaller/pyinstaller/tree/v6.22.3) |
| Python 3.12.6 | [CPython source at v3.12.6](https://github.com/python/cpython/tree/v3.12.6) |

The relevant copyright and license terms also appear in
[Qt's LGPL notice](https://doc.qt.io/qt-6/lgpl.html) and
[Qt WebEngine's Chromium licensing index](https://doc.qt.io/qtwebengine/qtwebengine-licensing.html).

## Rebuild with modified Qt libraries

You may modify the LGPL-covered libraries and reverse engineer MathClip to
debug those library modifications. The tagged source contains the application
code, dependency lock, asset hashes, and PyInstaller spec needed to recombine
the application with compatible replacement libraries.

1. Check out `v0.1.2` and use the [build prerequisites](README.md#build-from-source).
   Run `uv sync --locked --python 3.12`, then
   `uv run --no-sync python scripts/vendor.py`.
2. Build your modified libraries from the corresponding source above. Install
   ABI-compatible replacement PySide6 wheels into the prepared environment, or
   replace the corresponding Qt runtime binaries in the installed PySide6
   package. For a replacement wheel, use
   `uv pip install --python .venv/Scripts/python.exe --no-deps --reinstall <wheel>`.
   Keep the Windows x64 architecture and the Qt and PySide ABI compatible.
3. Run `uv run --no-sync pyinstaller --clean --noconfirm packaging/MathClip.spec`.
   This uses the replacement libraries in the environment and writes a new
   `dist/MathClip.exe`.

## Other bundled components

- [Pix2Text MFR 1.5 (KV-Cached)](https://huggingface.co/strangelab/pix2text-mfr-1.5-onnx-cache)
  (derived from [breezedeus/pix2text-mfr-1.5](https://huggingface.co/breezedeus/pix2text-mfr-1.5))
  model and tokenizer are marked MIT. The pinned artifacts are in `vendor-lock.json`.
- Optional downloadable model: [PP-FormulaNet_plus-M](https://huggingface.co/PaddlePaddle/PP-FormulaNet_plus-M)
  (ONNX distribution via [opendatalab/MinerU-4_models_onnx](https://huggingface.co/opendatalab/MinerU-4_models_onnx)),
  licensed under Apache-2.0 and downloaded only upon explicit user request.
- Optional downloadable model: [RapidLaTeXOCR](https://github.com/RapidAI/RapidLaTeXOCR),
  licensed under MIT and downloaded only upon explicit user request.
- [KaTeX 0.16.28](https://github.com/KaTeX/KaTeX/tree/v0.16.28) supplies the
  bundled scripts, styles, and fonts under its upstream license.
- [ONNX Runtime](https://github.com/microsoft/onnxruntime),
  [tokenizers](https://github.com/huggingface/tokenizers),
  [Pillow](https://github.com/python-pillow/Pillow), and
  [NumPy](https://github.com/numpy/numpy) support local inference and image
  processing. Their versions are in `uv.lock`.
