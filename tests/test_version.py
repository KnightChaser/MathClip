import tomllib
import unittest
from pathlib import Path

import mathclip
from mathclip.version import (
    APP_DEVELOPER,
    APP_NAME,
    APP_VERSION,
    RELEASES_URL,
    REPOSITORY_URL,
    load_third_party_notices,
)


class VersionMetadataTests(unittest.TestCase):
    def test_version_matches_pyproject_and_package(self):
        pyproject = tomllib.loads(Path("pyproject.toml").read_text("utf-8"))
        self.assertEqual(pyproject["project"]["version"], APP_VERSION)
        self.assertEqual(mathclip.__version__, APP_VERSION)
        self.assertEqual(APP_NAME, "MathClip")
        self.assertEqual(APP_DEVELOPER, "KnightChaser")

    def test_project_urls_and_third_party_notices(self):
        self.assertEqual(REPOSITORY_URL, "https://github.com/KnightChaser/MathClip")
        self.assertEqual(
            RELEASES_URL, "https://github.com/KnightChaser/MathClip/releases"
        )
        notices = load_third_party_notices()
        self.assertIn("PySide6", notices)
        self.assertIn("KaTeX", notices)
