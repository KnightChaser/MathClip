import unittest

from PIL import Image, ImageDraw

from mathclip.ocr.preprocessing import PreprocessingOptions, preprocess_image


class PreprocessingTests(unittest.TestCase):
    def test_identity_returns_independent_copy_without_mutating_source(self):
        source = Image.new("RGB", (24, 16), (250, 250, 250))
        source.putpixel((10, 8), (10, 20, 30))
        before = source.tobytes()

        result = preprocess_image(source, PreprocessingOptions())

        self.assertIsNot(result, source)
        self.assertEqual(result.tobytes(), before)
        result.putpixel((0, 0), (0, 0, 0))
        self.assertEqual(source.tobytes(), before)

    def test_clamped_enforces_parameter_bounds(self):
        clamped = PreprocessingOptions(
            contrast=10,
            brightness=999,
            padding=-5,
            invert=True,
        ).clamped()
        self.assertEqual(clamped.contrast, 50)
        self.assertEqual(clamped.brightness, 150)
        self.assertEqual(clamped.padding, 0)
        self.assertTrue(clamped.invert)

    def test_invert_grayscale_brightness_and_contrast(self):
        source = Image.new("RGB", (8, 8), (200, 100, 50))
        inverted = preprocess_image(source, PreprocessingOptions(invert=True))
        self.assertEqual(inverted.getpixel((0, 0)), (55, 155, 205))

        gray = preprocess_image(source, PreprocessingOptions(grayscale=True))
        r, g, b = gray.getpixel((0, 0))
        self.assertEqual((r, g, b), (r, r, r))

        brighter = preprocess_image(source, PreprocessingOptions(brightness=150))
        self.assertGreater(brighter.getpixel((0, 0))[1], 100)

        higher_contrast = preprocess_image(source, PreprocessingOptions(contrast=200))
        self.assertIsInstance(higher_contrast.getpixel((0, 0)), tuple)

    def test_auto_crop_handles_light_dark_blank_transparent_and_low_contrast(self):
        # Light background with a dark mark
        light = Image.new("RGB", (60, 40), (255, 255, 255))
        ImageDraw.Draw(light).rectangle((20, 12, 30, 22), fill=(0, 0, 0))
        cropped_light = preprocess_image(light, PreprocessingOptions(auto_crop=True))
        self.assertLess(cropped_light.width, light.width)
        self.assertLess(cropped_light.height, light.height)

        # Dark background with a light mark
        dark = Image.new("RGB", (60, 40), (15, 15, 20))
        ImageDraw.Draw(dark).rectangle((22, 14, 32, 24), fill=(240, 240, 240))
        cropped_dark = preprocess_image(dark, PreprocessingOptions(auto_crop=True))
        self.assertLess(cropped_dark.width, dark.width)
        self.assertLess(cropped_dark.height, dark.height)

        # Blank uniform image remains unchanged
        blank = Image.new("RGB", (40, 30), (245, 245, 245))
        cropped_blank = preprocess_image(blank, PreprocessingOptions(auto_crop=True))
        self.assertEqual(cropped_blank.size, blank.size)

        # Transparent RGBA image composites onto white before cropping
        rgba = Image.new("RGBA", (50, 40), (0, 0, 0, 0))
        ImageDraw.Draw(rgba).rectangle((18, 12, 28, 22), fill=(0, 0, 0, 255))
        cropped_rgba = preprocess_image(rgba, PreprocessingOptions(auto_crop=True))
        self.assertEqual(cropped_rgba.mode, "RGB")
        self.assertEqual(cropped_rgba.getpixel((0, 0)), (255, 255, 255))
        self.assertLess(cropped_rgba.width, rgba.width)

        # Low-contrast expression is preserved, not wiped
        low_contrast = Image.new("RGB", (50, 40), (220, 220, 220))
        ImageDraw.Draw(low_contrast).rectangle((20, 15, 30, 25), fill=(195, 195, 195))
        cropped_low = preprocess_image(
            low_contrast, PreprocessingOptions(auto_crop=True)
        )
        self.assertLess(cropped_low.width, low_contrast.width)

    def test_padding_and_determinism(self):
        source = Image.new("RGB", (20, 10), (240, 240, 240))
        ImageDraw.Draw(source).point((10, 5), fill=(0, 0, 0))
        opts = PreprocessingOptions(
            contrast=130,
            brightness=110,
            padding=8,
            grayscale=True,
            auto_contrast=True,
            auto_crop=True,
        )
        first = preprocess_image(source, opts)
        second = preprocess_image(source, opts)
        self.assertEqual(first.tobytes(), second.tobytes())
        self.assertGreaterEqual(first.width, 16)
        self.assertGreaterEqual(first.height, 16)
