"""Deterministic Pillow-based image preprocessing for OCR retry."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from PIL import Image, ImageEnhance, ImageOps

if TYPE_CHECKING:
    import numpy as np


@dataclass(frozen=True)
class PreprocessingOptions:
    """User-adjustable preprocessing parameters applied before model inference."""

    contrast: int = 100
    brightness: int = 100
    padding: int = 0
    invert: bool = False
    grayscale: bool = False
    auto_contrast: bool = False
    auto_crop: bool = False

    def is_identity(self) -> bool:
        return (
            self.contrast == 100
            and self.brightness == 100
            and self.padding == 0
            and not self.invert
            and not self.grayscale
            and not self.auto_contrast
            and not self.auto_crop
        )

    def clamped(self) -> "PreprocessingOptions":
        return PreprocessingOptions(
            contrast=max(50, min(250, int(self.contrast))),
            brightness=max(50, min(150, int(self.brightness))),
            padding=max(0, min(64, int(self.padding))),
            invert=bool(self.invert),
            grayscale=bool(self.grayscale),
            auto_contrast=bool(self.auto_contrast),
            auto_crop=bool(self.auto_crop),
        )


def _to_rgb(image: Image.Image) -> Image.Image:
    """Normalize any image mode to RGB, compositing transparency onto white."""
    if image.mode in ("RGBA", "LA") or (
        image.mode == "P" and "transparency" in image.info
    ):
        rgba = image.convert("RGBA")
        background = Image.new("RGB", rgba.size, (255, 255, 255))
        background.paste(rgba, mask=rgba.getchannel("A"))
        return background
    return image.convert("RGB")


def _border_pixels(array: np.ndarray) -> np.ndarray:
    """Return the 1-px outer border pixels of a 2D or 3D image array."""
    import numpy as np

    if array.shape[0] <= 2 or array.shape[1] <= 2:
        return array.reshape(-1, *array.shape[2:])
    top = array[0, :]
    bottom = array[-1, :]
    left = array[1:-1, 0]
    right = array[1:-1, -1]
    return np.concatenate((top, bottom, left, right), axis=0)


def _auto_crop(image: Image.Image) -> Image.Image:
    """Crop uniform outer margins without clipping low-contrast or dark-mode math."""
    import numpy as np

    gray = np.asarray(ImageOps.grayscale(image), dtype=np.uint8)
    if gray.size == 0:
        return image

    bg = int(np.median(_border_pixels(gray)))
    diff = np.abs(gray.astype(np.int16) - bg)
    max_diff = int(diff.max())
    if max_diff < 12:
        return image

    threshold = max(12, int(max_diff * 0.1))
    ys, xs = np.nonzero(diff >= threshold)
    if ys.size == 0 or xs.size == 0:
        return image

    height, width = gray.shape
    left = max(0, int(xs.min()) - 2)
    top = max(0, int(ys.min()) - 2)
    right = min(width - 1, int(xs.max()) + 2)
    bottom = min(height - 1, int(ys.max()) + 2)
    return image.crop((left, top, right + 1, bottom + 1))


def preprocess_image(
    image: Image.Image, options: PreprocessingOptions | None = None
) -> Image.Image:
    """Return a preprocessed copy of image without mutating the original.

    Deterministic operation order:
    1. Normalize to RGB (compositing transparency onto white).
    2. Grayscale conversion (if enabled).
    3. Color inversion (if enabled).
    4. Auto contrast (if enabled).
    5. Brightness adjustment (if != 100%).
    6. Contrast adjustment (if != 100%).
    7. Auto crop (if enabled).
    8. Padding expansion using median border color (if > 0 px).
    """
    opts = options.clamped() if options is not None else PreprocessingOptions()
    if opts.is_identity():
        return image.copy()

    result = _to_rgb(image)
    if opts.grayscale:
        result = ImageOps.grayscale(result).convert("RGB")
    if opts.invert:
        result = ImageOps.invert(result)
    if opts.auto_contrast:
        result = ImageOps.autocontrast(result)
    if opts.brightness != 100:
        result = ImageEnhance.Brightness(result).enhance(opts.brightness / 100.0)
    if opts.contrast != 100:
        result = ImageEnhance.Contrast(result).enhance(opts.contrast / 100.0)
    if opts.auto_crop:
        result = _auto_crop(result)
    if opts.padding > 0:
        import numpy as np

        border = _border_pixels(np.asarray(result, dtype=np.uint8))
        fill = tuple(int(v) for v in np.median(border, axis=0))
        result = ImageOps.expand(result, border=opts.padding, fill=fill)
    return result
