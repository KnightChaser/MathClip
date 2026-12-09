"""Model catalog, persistent storage, and verified downloader."""

from .catalog import ModelArtifact, ModelEntry, load_catalog, validate_model_entry
from .downloader import DownloadCancelled, ModelDownloadWorker, download_model
from .store import ModelState, ModelStore, default_app_data_dir, sha256_file

__all__ = [
    "DownloadCancelled",
    "ModelArtifact",
    "ModelDownloadWorker",
    "ModelEntry",
    "ModelState",
    "ModelStore",
    "default_app_data_dir",
    "download_model",
    "load_catalog",
    "sha256_file",
    "validate_model_entry",
]
