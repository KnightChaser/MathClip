"""Persistent per-user model storage and integrity verification."""

import hashlib
import os
import shutil
import threading
from collections.abc import Callable
from enum import Enum, auto
from pathlib import Path

from ..ocr.base import vendor_path
from .catalog import ModelEntry, validate_model_entry

_HASH_CHUNK_SIZE = 1024 * 1024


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


def sha256_file(
    path: Path,
    *,
    on_chunk: Callable[[int], None] | None = None,
) -> str:
    """Compute the lowercase SHA-256 hex digest of a file."""
    if on_chunk is None:
        with path.open("rb") as stream:
            return hashlib.file_digest(stream, "sha256").hexdigest().lower()
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(_HASH_CHUNK_SIZE):
            digest.update(chunk)
            on_chunk(len(chunk))
    return digest.hexdigest().lower()


class ModelStore:
    """Manages local model directories, verification, and atomic installation."""

    def __init__(
        self,
        base_dir: Path | None = None,
        bundled_dir: Path | None = None,
    ) -> None:
        self._base_dir = (base_dir or default_app_data_dir()).resolve()
        self._bundled_dir = bundled_dir or vendor_path("pix")
        self._hash_cache: dict[Path, tuple[int, int, str]] = {}
        self._cache_lock = threading.Lock()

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

    def _cached_sha256(
        self,
        file_path: Path,
        size: int,
        mtime_ns: int,
        *,
        on_chunk: Callable[[int], None] | None = None,
    ) -> str:
        with self._cache_lock:
            cached = self._hash_cache.get(file_path)
        if cached is not None and cached[0] == size and cached[1] == mtime_ns:
            if on_chunk is not None:
                on_chunk(size)
            return cached[2]
        digest = (
            sha256_file(file_path, on_chunk=on_chunk)
            if on_chunk is not None
            else sha256_file(file_path)
        )
        with self._cache_lock:
            self._hash_cache[file_path] = (size, mtime_ns, digest)
        return digest

    def quick_check_directory(self, entry: ModelEntry, directory: Path) -> bool:
        """Fast presence and byte-size check without reading file contents."""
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
        except OSError:
            return False
        return True

    def quick_status(self, entry: ModelEntry) -> ModelState:
        """Return model state using only existence and file size checks."""
        target = self.model_dir(entry)
        if entry.bundled:
            return (
                ModelState.BUNDLED
                if self.quick_check_directory(entry, target)
                else ModelState.CORRUPTED
            )
        if not target.exists():
            return ModelState.NOT_INSTALLED
        return (
            ModelState.INSTALLED
            if self.quick_check_directory(entry, target)
            else ModelState.CORRUPTED
        )

    def verify_directory(
        self,
        entry: ModelEntry,
        directory: Path,
        *,
        on_chunk: Callable[[int], None] | None = None,
    ) -> bool:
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
                stat = file_path.stat()
                if stat.st_size != artifact.size:
                    return False
                digest = self._cached_sha256(
                    file_path,
                    stat.st_size,
                    stat.st_mtime_ns,
                    on_chunk=on_chunk,
                )
                if digest != artifact.sha256.lower():
                    return False
        except OSError:
            return False
        return True

    def status(
        self,
        entry: ModelEntry,
        *,
        on_chunk: Callable[[int], None] | None = None,
    ) -> ModelState:
        target = self.model_dir(entry)
        if entry.bundled:
            return (
                ModelState.BUNDLED
                if self.verify_directory(entry, target, on_chunk=on_chunk)
                else ModelState.CORRUPTED
            )
        if not target.exists():
            return ModelState.NOT_INSTALLED
        return (
            ModelState.INSTALLED
            if self.verify_directory(entry, target, on_chunk=on_chunk)
            else ModelState.CORRUPTED
        )

    def _clear_cache_under(self, root: Path) -> None:
        resolved = root.resolve()
        with self._cache_lock:
            stale = [path for path in self._hash_cache if path.is_relative_to(resolved)]
            for path in stale:
                self._hash_cache.pop(path, None)

    def has_enough_disk_space(self, required_bytes: int) -> bool:
        probe = self._base_dir
        while not probe.exists() and probe.parent != probe:
            probe = probe.parent
        return shutil.disk_usage(probe).free >= required_bytes

    def install_from_staging(self, entry: ModelEntry, staging_dir: Path) -> Path:
        if entry.bundled:
            raise ValueError("Bundled models cannot be reinstalled.")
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
        self._clear_cache_under(target)
        return target

    def remove(self, entry: ModelEntry) -> None:
        if entry.bundled:
            raise ValueError("Bundled models cannot be removed.")
        validate_model_entry(entry)
        model_root = (self.models_root / entry.model_id).resolve()
        if not model_root.is_relative_to(self.models_root.resolve()):
            raise ValueError(f"Unsafe model path for {entry.model_id}")
        if model_root.exists():
            shutil.rmtree(model_root)
        self._clear_cache_under(model_root)
