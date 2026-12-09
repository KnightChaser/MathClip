"""Trusted local model catalog schema and validation."""

import json
import re
from dataclasses import dataclass
from pathlib import Path

_SAFE_SEGMENT = re.compile(r"^[A-Za-z0-9._-]+$")
_SHA256_HEX = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True)
class ModelArtifact:
    """Single pinned artifact belonging to a cataloged OCR model."""

    filename: str
    url: str
    size: int
    sha256: str


@dataclass(frozen=True)
class ModelEntry:
    """Trusted metadata for a bundled or optional downloadable OCR model."""

    model_id: str
    display_name: str
    description: str
    engine: str
    bundled: bool
    repository: str
    revision: str
    license: str
    files: tuple[ModelArtifact, ...]
    total_size: int
    runtime: str
    device: str


def _validate_safe_segment(value: str, label: str) -> None:
    if (
        not value
        or value in {".", ".."}
        or not _SAFE_SEGMENT.fullmatch(value)
        or ".." in value
    ):
        raise ValueError(f"Unsafe {label}: {value!r}")


def validate_model_entry(entry: ModelEntry) -> None:
    """Validate catalog entry fields against path traversal and missing digests."""
    _validate_safe_segment(entry.model_id, "model_id")
    _validate_safe_segment(entry.revision, "revision")
    if not entry.display_name.strip():
        raise ValueError("display_name must be non-empty.")
    if not entry.engine.strip():
        raise ValueError("engine must be non-empty.")
    if not entry.files:
        raise ValueError(f"Model {entry.model_id} has no artifact entries.")

    seen_files: set[str] = set()
    computed_total = 0
    for artifact in entry.files:
        _validate_safe_segment(artifact.filename, "filename")
        if artifact.filename in seen_files:
            raise ValueError(f"Duplicate artifact filename: {artifact.filename}")
        seen_files.add(artifact.filename)
        if artifact.size <= 0:
            raise ValueError(f"Invalid size for {artifact.filename}: {artifact.size}")
        if not _SHA256_HEX.fullmatch(artifact.sha256.lower()):
            raise ValueError(f"Invalid SHA-256 digest for {artifact.filename}")
        if not entry.bundled and not artifact.url.startswith("https://"):
            raise ValueError(f"Optional artifact URL must use HTTPS: {artifact.url!r}")
        computed_total += artifact.size

    if entry.total_size != computed_total:
        raise ValueError(
            f"total_size mismatch for {entry.model_id}: "
            f"{entry.total_size} != {computed_total}"
        )


def load_catalog(path: Path | None = None) -> tuple[ModelEntry, ...]:
    """Load and validate the local model catalog."""
    catalog_path = path or Path(__file__).with_name("catalog.json")
    raw_entries = json.loads(catalog_path.read_text("utf-8"))
    if not isinstance(raw_entries, list):
        raise ValueError("Model catalog must be a JSON array.")

    entries: list[ModelEntry] = []
    seen_ids: set[str] = set()
    for raw in raw_entries:
        files = tuple(
            ModelArtifact(
                filename=item["filename"],
                url=item["url"],
                size=int(item["size"]),
                sha256=item["sha256"].lower(),
            )
            for item in raw["files"]
        )
        entry = ModelEntry(
            model_id=raw["model_id"],
            display_name=raw["display_name"],
            description=raw["description"],
            engine=raw["engine"],
            bundled=bool(raw["bundled"]),
            repository=raw["repository"],
            revision=raw["revision"],
            license=raw["license"],
            files=files,
            total_size=int(raw["total_size"]),
            runtime=raw["runtime"],
            device=raw["device"],
        )
        validate_model_entry(entry)
        if entry.model_id in seen_ids:
            raise ValueError(f"Duplicate model_id in catalog: {entry.model_id}")
        seen_ids.add(entry.model_id)
        entries.append(entry)
    return tuple(entries)
