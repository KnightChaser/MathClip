"""Asynchronous, SHA-256-verified downloader for optional OCR models."""

import shutil
import tempfile
import threading
from collections.abc import Callable
from pathlib import Path
from urllib.request import urlopen

from PySide6.QtCore import QThread, Signal

from .catalog import ModelEntry, validate_model_entry
from .store import ModelState, ModelStore

_CHUNK_SIZE = 65_536


class DownloadCancelled(Exception):
    """Raised when a model download is cancelled by the user."""


def download_model(
    entry: ModelEntry,
    store: ModelStore,
    *,
    on_progress: Callable[[int, int], None] | None = None,
    on_state: Callable[[ModelState], None] | None = None,
    is_cancelled: Callable[[], bool] | None = None,
    opener=urlopen,
    timeout: float = 30.0,
) -> Path:
    """Download, verify, and atomically install an optional cataloged model."""
    validate_model_entry(entry)
    if entry.bundled:
        raise ValueError("The bundled default model does not require downloading.")
    if not store.has_enough_disk_space(entry.total_size):
        raise OSError("Insufficient disk space to download the selected model.")

    store.downloads_root.mkdir(parents=True, exist_ok=True)
    staging = Path(
        tempfile.mkdtemp(prefix=f"{entry.model_id}-", dir=store.downloads_root)
    )
    downloaded = 0
    try:
        if on_state is not None:
            on_state(ModelState.DOWNLOADING)
        for artifact in entry.files:
            dest_path = staging / artifact.filename
            with (
                opener(artifact.url, timeout=timeout) as response,
                dest_path.open("wb") as out,
            ):
                while chunk := response.read(_CHUNK_SIZE):
                    if is_cancelled is not None and is_cancelled():
                        raise DownloadCancelled("Model download cancelled.")
                    out.write(chunk)
                    downloaded += len(chunk)
                    if on_progress is not None:
                        on_progress(downloaded, entry.total_size)

        if is_cancelled is not None and is_cancelled():
            raise DownloadCancelled("Model download cancelled.")

        if on_state is not None:
            on_state(ModelState.VERIFYING)
        return store.install_from_staging(entry, staging)
    finally:
        if staging.exists():
            shutil.rmtree(staging, ignore_errors=True)


class ModelDownloadWorker(QThread):
    """Background Qt worker for downloading and verifying an optional model."""

    progress = Signal(str, int, int)
    state_changed = Signal(str, object)
    completed = Signal(str, str)
    failed = Signal(str, str)
    cancelled = Signal(str)

    def __init__(self, entry: ModelEntry, store: ModelStore, parent=None) -> None:
        super().__init__(parent)
        self._entry = entry
        self._store = store
        self._cancel_event = threading.Event()

    def cancel(self) -> None:
        self._cancel_event.set()

    def run(self) -> None:
        model_id = self._entry.model_id
        try:
            installed_dir = download_model(
                self._entry,
                self._store,
                on_progress=lambda done, total: self.progress.emit(
                    model_id, done, total
                ),
                on_state=lambda state: self.state_changed.emit(model_id, state),
                is_cancelled=self._cancel_event.is_set,
            )
            self.completed.emit(model_id, str(installed_dir))
        except DownloadCancelled:
            self.cancelled.emit(model_id)
        except Exception as error:
            self.failed.emit(model_id, f"Download failed. {error}")
