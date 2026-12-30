import unittest

from mathclip.ui.theme import build_stylesheet, resolve_theme


class ThemeTests(unittest.TestCase):
    def test_resolve_theme_handles_light_dark_and_system(self):
        self.assertEqual(resolve_theme("light", system_dark=True), "light")
        self.assertEqual(resolve_theme("dark", system_dark=False), "dark")
        self.assertEqual(resolve_theme("system", system_dark=True), "dark")
        self.assertEqual(resolve_theme("system", system_dark=False), "light")

    def test_build_stylesheet_returns_distinct_nonempty_sheets(self):
        light = build_stylesheet("light")
        dark = build_stylesheet("dark")
        self.assertTrue(light.strip())
        self.assertTrue(dark.strip())
        self.assertNotEqual(light, dark)
        self.assertIn("QWidget#originalView", light)
        self.assertIn("QWidget#originalView", dark)
        self.assertNotIn("QLabel#originalView", light)
        self.assertNotIn("QLabel#originalView", dark)
        self.assertIn("QComboBox QAbstractItemView", light)
        self.assertIn("QComboBox QAbstractItemView", dark)
        self.assertNotIn("$", light)
        self.assertNotIn("$", dark)
