"""Asynchronous GitHub Releases update checker."""

import json
import re
from dataclasses import dataclass
from enum import Enum, auto
from urllib.error import HTTPError, URLError
from urllib.request import Request

from PySide6.QtCore import QThread, Signal

from .net import open_https
from .version import APP_VERSION, RELEASES_URL, REPOSITORY_URL

LATEST_RELEASE_API = (
    "https://api.github.com/repos/KnightChaser/MathClip/releases/latest"
)
_VERSION_RE = re.compile(r"^[vV]?(\d+(?:\.\d+)*)$")


class UpdateStatus(Enum):
    """Outcome of a GitHub Releases update check."""

    UP_TO_DATE = auto()
    UPDATE_AVAILABLE = auto()
    FAILED = auto()


@dataclass(frozen=True)
class UpdateCheckResult:
    """Result returned by check_for_updates()."""

    status: UpdateStatus
    current_version: str
    latest_version: str | None = None
    release_url: str = RELEASES_URL
    message: str = ""


def parse_stable_version(tag: str) -> tuple[int, ...] | None:
    """Parse a stable version tag (e.g. 'v0.2.0') into an integer tuple."""
    match = _VERSION_RE.fullmatch(tag.strip())
    if not match:
        return None
    return tuple(int(part) for part in match.group(1).split("."))


def is_newer_version(latest: str, current: str) -> bool:
    """Return True if latest represents a strictly newer stable version."""
    latest_parts = parse_stable_version(latest)
    current_parts = parse_stable_version(current)
    if latest_parts is None or current_parts is None:
        return False
    width = max(len(latest_parts), len(current_parts))
    padded_latest = latest_parts + (0,) * (width - len(latest_parts))
    padded_current = current_parts + (0,) * (width - len(current_parts))
    return padded_latest > padded_current


def check_for_updates(
    current_version: str = APP_VERSION,
    *,
    opener=open_https,
    timeout: float = 10.0,
) -> UpdateCheckResult:
    """Query GitHub Releases for a newer stable MathClip version."""
    request = Request(
        LATEST_RELEASE_API,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": f"MathClip/{current_version}",
        },
    )
    try:
        with opener(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        if error.code in {403, 429}:
            msg = "GitHub API rate limit reached. Try again later."
        else:
            msg = f"Update check failed (HTTP {error.code})."
        return UpdateCheckResult(UpdateStatus.FAILED, current_version, message=msg)
    except (URLError, OSError, TimeoutError, ValueError) as error:
        return UpdateCheckResult(
            UpdateStatus.FAILED,
            current_version,
            message=f"Update check failed: {error}",
        )

    if not isinstance(payload, dict):
        return UpdateCheckResult(
            UpdateStatus.FAILED,
            current_version,
            message="Update check failed: unexpected response format.",
        )

    if payload.get("draft") or payload.get("prerelease"):
        return UpdateCheckResult(
            UpdateStatus.UP_TO_DATE,
            current_version,
            latest_version=current_version,
            message="No newer stable release is available.",
        )

    tag = payload.get("tag_name")
    if not isinstance(tag, str) or parse_stable_version(tag) is None:
        return UpdateCheckResult(
            UpdateStatus.FAILED,
            current_version,
            message="Update check failed: invalid release version tag.",
        )

    latest = tag.lstrip("vV")
    html_url = payload.get("html_url", RELEASES_URL)
    if not isinstance(html_url, str) or not html_url.startswith(f"{REPOSITORY_URL}/"):
        html_url = RELEASES_URL

    if is_newer_version(latest, current_version):
        return UpdateCheckResult(
            UpdateStatus.UPDATE_AVAILABLE,
            current_version,
            latest_version=latest,
            release_url=html_url,
            message=f"MathClip {latest} is available (installed: {current_version}).",
        )
    return UpdateCheckResult(
        UpdateStatus.UP_TO_DATE,
        current_version,
        latest_version=latest,
        release_url=html_url,
        message=f"MathClip {current_version} is up to date.",
    )


class UpdateCheckWorker(QThread):
    """Background Qt worker for manual update checks."""

    completed = Signal(object)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)

    def run(self) -> None:
        self.completed.emit(check_for_updates(APP_VERSION))
