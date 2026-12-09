"""Centralized application version and project metadata."""

from pathlib import Path

from .ocr.base import vendor_path

APP_NAME = "MathClip"
APP_VERSION = "0.2.0"
APP_DEVELOPER = "KnightChaser"
APP_DESCRIPTION = (
    "Offline Windows utility for capturing and editing mathematical notation."
)
REPOSITORY_URL = "https://github.com/KnightChaser/MathClip"
RELEASES_URL = "https://github.com/KnightChaser/MathClip/releases"


def load_third_party_notices() -> str:
    """Load bundled or repository THIRD_PARTY.md attribution text."""
    candidates = (
        vendor_path("THIRD_PARTY.md"),
        Path(__file__).resolve().parent.parent / "THIRD_PARTY.md",
    )
    for path in candidates:
        if path.is_file():
            return path.read_text("utf-8")
    return "Third-party attribution notices are available in THIRD_PARTY.md."
