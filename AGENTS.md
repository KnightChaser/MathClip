# MathClip contributor instructions

- Use Python 3.12 x64 on Windows and uv. Commit uv.lock when changing dependencies.
- Format and lint with `uv run ruff format --check` and `uv run ruff check`.
- Write code, documentation, and comments in English. Follow PEP 8.
- Keep OCR offline. Pin vendor inputs by SHA-256 and keep models and build artifacts out of Git.
- Preserve the original screen crop until review ends. Copy only on explicit user action.
- Verify the normal Windows entry point and test a one-file build before reporting packaging success.
