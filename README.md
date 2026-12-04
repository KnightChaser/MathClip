# MathClip

MathClip captures a screen region and transcribes it locally with Pix2Text MFR 1.5.
Choose **Capture area** or press **Ctrl+Alt+M**, select a formula, compare the
image with the rendered LaTeX, and edit the source before selecting
**Copy LaTeX**. The close button hides the review window to the tray. Use the
tray menu to reopen it or exit.

## Build the Windows x64 executable

Use PowerShell on Windows x64. If [uv](https://docs.astral.sh/uv/) is missing,
install it and open a new PowerShell window:

```powershell
winget install --id astral-sh.uv -e
```

From the root of the MathClip checkout, run:

```powershell
.\scripts\build.ps1
```

The script selects Python 3.12 through uv, installs the locked dependencies,
downloads and verifies the pinned Pix2Text and KaTeX assets, and builds
`dist/MathClip.exe`. Allow internet access on the initial build for any
missing dependencies and assets. Before rebuilding, exit any running copy of
`dist/MathClip.exe` from the tray menu so PyInstaller can replace it.
The EXE bundles the Python runtime,
ONNX model, Qt, and KaTeX assets and runs offline.

On success, the terminal prints the absolute EXE path, its size in bytes,
and the SHA-1, SHA-256, and SHA-512 hashes. The same hashes are saved beside
the EXE as `MathClip.sha1`, `MathClip.sha256`, and `MathClip.sha512`.
Use SHA-256 for integrity checks. SHA-1 is included for compatibility.

For a build without downloads after the dependencies and assets are available,
run `.\scripts\build.ps1 -Offline`. If uv is installed outside your PATH,
pass its full executable path with `-Uv`.

To independently verify a saved SHA-256 against the EXE:

```powershell
$expected = (Get-Content .\dist\MathClip.sha256 -Raw).Trim().Split(' ')[0]
$actual = (Get-FileHash .\dist\MathClip.exe -Algorithm SHA256).Hash
$actual -ieq $expected
```

PyInstaller extracts bundled support files to a temporary directory at startup.
See [third-party resources](THIRD_PARTY.md) before distributing a binary.

## Develop on Windows

```powershell
uv sync --locked --python 3.12
uv run --no-sync python scripts/vendor.py
uv run --no-sync python launcher.py
uv run --no-sync ruff check .
uv run --no-sync ruff format --check .
```

OCR output can contain valid LaTeX that differs from the selected formula, so
copy is a separate action after review.

## Current milestone

The first milestone includes frozen desktop capture, a global review
hotkey, local OCR, editable LaTeX with a live preview, and explicit LaTeX
clipboard copy. It keeps the selected image in memory.
