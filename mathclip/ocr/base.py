"""Common OCR engine interface, request/result types, and vendor path helper."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

from PIL import Image

from .preprocessing import PreprocessingOptions


def vendor_path(*parts: str) -> Path:
    """Resolve a path inside the bundled vendor directory."""
    return Path(__file__).resolve().parent.parent.parent.joinpath("vendor", *parts)


def create_cpu_session(model_path: Path):
    """Create a CPU-only ONNX Runtime InferenceSession with standard threading."""
    import onnxruntime as ort

    options = ort.SessionOptions()
    options.intra_op_num_threads = 4
    options.inter_op_num_threads = 1
    return ort.InferenceSession(
        str(model_path),
        options,
        providers=["CPUExecutionProvider"],
    )


class OCREngine(Protocol):
    """Common interface implemented by all MathClip OCR engines."""

    model_id: str

    def recognize(self, image: Image.Image) -> str:
        """Recognize mathematical notation from an image and return LaTeX."""
        ...

    def close(self) -> None:
        """Release model sessions and associated resources."""
        ...


@dataclass(frozen=True)
class OCRRequest:
    """Immutable recognition request submitted to the OCR worker."""

    request_id: int
    model_id: str
    image: Image.Image
    preprocessing: PreprocessingOptions = field(default_factory=PreprocessingOptions)


@dataclass(frozen=True)
class OCRResult:
    """Recognition result emitted by the OCR worker."""

    request_id: int
    model_id: str
    latex: str
    elapsed_seconds: float
