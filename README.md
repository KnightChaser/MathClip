# MathClip

MathClip captures a screen region and transcribes it locally with Pix2Text MFR 1.5.
Choose **Capture area** or press **Ctrl+Alt+M**, select a formula, compare the
image with the rendered LaTeX, and edit the source before selecting
**Copy LaTeX**. The close button hides the review window to the tray. Use the
tray menu to reopen it or exit.

## Develop on Windows

Use a 64-bit Python 3.12 interpreter and [uv](https://docs.astral.sh/uv/).

```powershell
uv sync --locked
uv run --no-sync python scripts/vendor.py
uv run --no-sync python launcher.py
uv run --no-sync ruff check .
uv run --no-sync ruff format --check .
```

The vendor script fetches pinned Pix2Text ONNX resources and the local KaTeX
package at build time. The application reads them from disk. OCR output can
contain valid LaTeX that differs from the selected formula, so copy is a
separate action after review.

## Build the Windows x64 executable

```powershell
uv run --no-sync python scripts/vendor.py
.\scripts\build.ps1
```

The result is `dist/MathClip.exe`. The executable contains the Python
runtime, ONNX models, Qt, and KaTeX assets. PyInstaller extracts support
files to a temporary directory at startup. See [third-party resources](THIRD_PARTY.md)
before distributing a binary.

## Current milestone

The first milestone includes frozen desktop capture, a global review
hotkey, local OCR, editable LaTeX with a live preview, and explicit LaTeX
clipboard copy. It keeps the selected image in memory.
