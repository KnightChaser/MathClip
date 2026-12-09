"""Registry of available OCR engine factories."""

from collections.abc import Callable
from typing import TYPE_CHECKING

from .base import OCREngine
from .pix2text import DEFAULT_MODEL_ID
from .pix2text_cached import Pix2TextCachedEngine
from .pp_formulanet import PPFormulaNetEngine
from .rapid_latex import RapidLaTeXOCREngine

if TYPE_CHECKING:
    from ..models.catalog import ModelEntry
    from ..models.store import ModelStore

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


_ENGINE_CLASSES = {
    "pix2text-cached": Pix2TextCachedEngine,
    "pp-formulanet": PPFormulaNetEngine,
    "rapid-latex": RapidLaTeXOCREngine,
}


def create_catalog_registry(
    catalog: "tuple[ModelEntry, ...]", store: "ModelStore"
) -> EngineRegistry:
    """Create an EngineRegistry backed by verified ModelStore installations."""
    from ..models.store import ModelState

    registry = EngineRegistry()
    for entry in catalog:
        engine_cls = _ENGINE_CLASSES.get(entry.engine)
        if engine_cls is None:
            continue

        def make_factory(
            item: "ModelEntry" = entry, cls=engine_cls
        ) -> Callable[[], OCREngine]:
            def factory() -> OCREngine:
                state = store.status(item)
                if state not in {ModelState.BUNDLED, ModelState.INSTALLED}:
                    raise RuntimeError(
                        f"Model '{item.display_name}' is not installed ({state.name})."
                    )
                return cls(store.model_dir(item))

            return factory

        registry.register(entry.model_id, make_factory())
    return registry
