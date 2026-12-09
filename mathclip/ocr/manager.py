"""Lifecycle manager keeping at most one active OCR engine in memory."""

from PIL import Image

from .base import OCREngine
from .registry import EngineRegistry


class EngineManager:
    """Lazily initializes, reuses, and safely switches OCR engines."""

    def __init__(self, registry: EngineRegistry) -> None:
        self._registry = registry
        self._active: OCREngine | None = None

    @property
    def active_model_id(self) -> str | None:
        return self._active.model_id if self._active is not None else None

    def get_engine(self, model_id: str) -> OCREngine:
        if self._active is not None and self._active.model_id == model_id:
            return self._active
        self.close()
        engine = self._registry.create(model_id)
        self._active = engine
        return engine

    def recognize(self, model_id: str, image: Image.Image) -> str:
        engine = self.get_engine(model_id)
        return engine.recognize(image)

    def close(self) -> None:
        if self._active is not None:
            engine = self._active
            self._active = None
            engine.close()
