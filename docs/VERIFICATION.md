# MathClip v0.2.0 Verification

## Automated Verification
- `uv run --no-sync python scripts/vendor.py --verify-only`: PASS (SHA-256 verified for `decoder_model.onnx`, `decoder_model_merged.onnx`, `encoder_model.onnx`, `generation_config.json`, `tokenizer.json`, and KaTeX 0.16.28).
- `uv run --no-sync ruff check .`: PASS.
- `uv run --no-sync ruff format --check mathclip tests`: PASS.
- `uv run --no-sync python -m unittest discover -s tests -v`: PASS (36/36 tests).

## 14-Formula CPU Benchmark Summary (Windows 11 x64)
- **Pix2Text MFR 1.5 (Cached)**: 13/14 formulas rendered cleanly in KaTeX (`0.35s–1.66s` per formula).
- **PP-FormulaNet_plus-M** (with UniMERNet margin crop + raw black padding): 14/14 formulas rendered cleanly in KaTeX.
- **Pix2Text MFR 1.5 (non-cached)**: Restored as the bundled default model alongside the cached variant.

## Manual Smoke Test Checklist
The source run and Windows x64 single-file build were exercised on Windows 11.
1. Open the overlay from **Capture area**, press Esc, and verify that the
   clipboard is unchanged.
2. Display a printed formula in another window and invoke **Ctrl+Alt+M**.
3. Drag around the formula and wait for local Pix2Text transcription.
4. Test **Retry**, **Retry with adjustments…**, model switching, and **Light/Dark/System** themes.
5. Open **About** to verify Markdown third-party notices and **Check for updates**.
6. Choose **Copy LaTeX** and compare the Windows clipboard to the edited source.
