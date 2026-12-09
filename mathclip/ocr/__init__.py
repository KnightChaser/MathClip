"""OCR engine abstraction, worker, and preprocessing package."""

from .base import OCREngine, OCRRequest, OCRResult, vendor_path
from .manager import EngineManager
from .pix2text import DEFAULT_MODEL_ID, Pix2TextEngine
from .pix2text_cached import PIX2TEXT_CACHED_MODEL_ID, Pix2TextCachedEngine
from .pp_formulanet import PP_FORMULANET_MODEL_ID, PPFormulaNetEngine
from .preprocessing import PreprocessingOptions, preprocess_image
from .registry import (
    EngineRegistry,
    create_catalog_registry,
    create_default_registry,
)
from .worker import OCRWorker

__all__ = [
    "DEFAULT_MODEL_ID",
    "EngineManager",
    "EngineRegistry",
    "OCREngine",
    "OCRRequest",
    "OCRResult",
    "OCRWorker",
    "PIX2TEXT_CACHED_MODEL_ID",
    "PPFormulaNetEngine",
    "PP_FORMULANET_MODEL_ID",
    "Pix2TextCachedEngine",
    "Pix2TextEngine",
    "PreprocessingOptions",
    "create_catalog_registry",
    "create_default_registry",
    "preprocess_image",
    "vendor_path",
]
