"""Persistent per-user model storage and integrity verification."""

import hashlib
import os
import shutil
from enum import Enum, auto
from pathlib import Path

from ..ocr.base import vendor_path
from .catalog import ModelEntry, validate_model_entry


class ModelState(Enum):
    """Lifecycle states for bundled and optional OCR models."""

    BUNDLED = auto()
    NOT_INSTALLED = auto()
    DOWNLOADING = auto()
    VERIFYING = auto()
    INSTALLED = auto()
    CORRUPTED = auto()


def default_app_data_dir() -> Path:
    """Return the persistent per-user MathClip data directory."""
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        return Path(local_app_data) / "MathClip"
    return Path.home() / "AppData" / "Local" / "MathClip"


def sha256_file(path: Path) -> str:
    """Compute the lowercase SHA-256 hex digest of a file."""
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest().lower()


class ModelStore:
    """Manages local model directories, verification, and atomic installation."""

    def __init__(
        self,
        base_dir: Path | None = None,
        bundled_dir: Path | None = None,
    ) -> None:
        self._base_dir = (base_dir or default_app_data_dir()).resolve()
        self._bundled_dir = bundled_dir or vendor_path("pix")

    @property
    def base_dir(self) -> Path:
        return self._base_dir

    @property
    def models_root(self) -> Path:
        return self._base_dir / "models"

    @property
    def downloads_root(self) -> Path:
        return self._base_dir / "downloads"

    def model_dir(self, entry: ModelEntry) -> Path:
        validate_model_entry(entry)
        if entry.bundled:
            return self._bundled_dir
        target = (self.models_root / entry.model_id / entry.revision).resolve()
        if not target.is_relative_to(self.models_root.resolve()):
            raise ValueError(f"Unsafe model path for {entry.model_id}")
        return target

    def verify_directory(self, entry: ModelEntry, directory: Path) -> bool:
        validate_model_entry(entry)
        try:
            if not directory.is_dir():
                return False
            resolved_dir = directory.resolve()
            for artifact in entry.files:
                file_path = (resolved_dir / artifact.filename).resolve()
                if not file_path.is_relative_to(resolved_dir):
                    return False
                if not file_path.is_file():
                    return False
                if file_path.stat().st_size != artifact.size:
                    return False
                if sha256_file(file_path) != artifact.sha256.lower():
                    return False
        except OSError:
            return False
        return True

    def status(self, entry: ModelEntry) -> ModelState:
        target = self.model_dir(entry)
        if entry.bundled:
            return (
                ModelState.BUNDLED
                if self.verify_directory(entry, target)
                else ModelState.CORRUPTED
            )
        if not target.exists():
            return ModelState.NOT_INSTALLED
        return (
            ModelState.INSTALLED
            if self.verify_directory(entry, target)
            else ModelState.CORRUPTED
        )

    def has_enough_disk_space(self, required_bytes: int) -> bool:
        probe = self._base_dir
        while not probe.exists() and probe.parent != probe:
            probe = probe.parent
        return shutil.disk_usage(probe).free >= required_bytes

    def install_from_staging(self, entry: ModelEntry, staging_dir: Path) -> Path:
        if entry.bundled:
            raise ValueError("The bundled default model cannot be reinstalled.")
        if not self.verify_directory(entry, staging_dir):
            raise ValueError(f"Model verification failed for {entry.model_id}.")

        target = self.model_dir(entry)
        target.parent.mkdir(parents=True, exist_ok=True)
        backup: Path | None = None
        if target.exists():
            backup = target.with_name(f"{target.name}.bak-{os.getpid()}")
            if backup.exists():
                shutil.rmtree(backup)
            target.replace(backup)
        try:
            staging_dir.replace(target)
        except Exception:
            if backup is not None and backup.exists() and not target.exists():
                backup.replace(target)
            raise
        if backup is not None and backup.exists():
            shutil.rmtree(backup, ignore_errors=True)
        return target

    def remove(self, entry: ModelEntry) -> None:
        if entry.bundled:
            raise ValueError("The bundled default model cannot be removed.")
        validate_model_entry(entry)
        model_root = (self.models_root / entry.model_id).resolve()
        if not model_root.is_relative_to(self.models_root.resolve()):
            raise ValueError(f"Unsafe model path for {entry.model_id}")
        if model_root.exists():
            shutil.rmtree(model_root)
