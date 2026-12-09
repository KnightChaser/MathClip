"""Registry of available OCR engine factories."""

from collections.abc import Callable

from .base import OCREngine
from .pix2text import DEFAULT_MODEL_ID
from .pix2text_cached import Pix2TextCachedEngine

EngineFactory = Callable[[], OCREngine]


class EngineRegistry:
    """Maps stable model IDs to lazy engine factory callables."""

    def __init__(self) -> None:
        self._factories: dict[str, EngineFactory] = {}

    def register(self, model_id: str, factory: EngineFactory) -> None:
        if not model_id:
            raise ValueError("model_id must be non-empty.")
        self._factories[model_id] = factory

    def has(self, model_id: str) -> bool:
        return model_id in self._factories

    def model_ids(self) -> tuple[str, ...]:
        return tuple(self._factories.keys())

    def create(self, model_id: str) -> OCREngine:
        try:
            factory = self._factories[model_id]
        except KeyError as error:
            raise KeyError(f"Unknown OCR model: {model_id}") from error
        return factory()


def create_default_registry() -> EngineRegistry:
    """Create the default registry with the bundled KV-cached Pix2Text engine."""
    registry = EngineRegistry()
    registry.register(DEFAULT_MODEL_ID, Pix2TextCachedEngine)
    return registry
