"""Persistent per-user application settings."""

import json
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

from .models.store import default_app_data_dir
from .ocr.pix2text import DEFAULT_MODEL_ID


@dataclass
class AppSettings:
    """User preferences persisted across MathClip restarts."""

    selected_model_id: str = DEFAULT_MODEL_ID
    theme: str = "system"


class SettingsStore:
    """Loads and atomically saves AppSettings to settings.json."""

    def __init__(self, path: Path | None = None) -> None:
        self._path = path or (default_app_data_dir() / "settings.json")

    @property
    def path(self) -> Path:
        return self._path

    def load(self) -> AppSettings:
        if not self._path.is_file():
            return AppSettings()
        try:
            raw = json.loads(self._path.read_text("utf-8"))
        except (OSError, ValueError):
            return AppSettings()
        if not isinstance(raw, dict):
            return AppSettings()
        model_id = raw.get("selected_model_id", DEFAULT_MODEL_ID)
        theme = raw.get("theme", "system")
        if not isinstance(model_id, str) or not model_id:
            model_id = DEFAULT_MODEL_ID
        if theme not in {"system", "light", "dark"}:
            theme = "system"
        return AppSettings(selected_model_id=model_id, theme=theme)

    def save(self, settings: AppSettings) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(asdict(settings), indent=2)
        tmp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                "w",
                encoding="utf-8",
                dir=self._path.parent,
                prefix="settings-",
                suffix=".tmp",
                delete=False,
            ) as handle:
                tmp_path = Path(handle.name)
                handle.write(payload)
            tmp_path.replace(self._path)
        except Exception:
            if tmp_path is not None:
                tmp_path.unlink(missing_ok=True)
            raise
