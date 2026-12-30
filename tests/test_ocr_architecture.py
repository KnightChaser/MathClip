import unittest

from PIL import Image

from mathclip.ocr import (
    DEFAULT_MODEL_ID,
    EngineManager,
    EngineRegistry,
    create_default_registry,
    vendor_path,
)


class _FakeEngine:
    def __init__(self, model_id: str, *, fail: bool = False) -> None:
        self.model_id = model_id
        self.fail = fail
        self.calls = 0
        self.closed = False

    def recognize(self, image: Image.Image) -> str:
        self.calls += 1
        if self.fail:
            raise RuntimeError("synthetic failure")
        return f"{self.model_id}:{image.width}x{image.height}"

    def close(self) -> None:
        self.closed = True


class OCRArchitectureTests(unittest.TestCase):
    def test_vendor_path_points_to_repo_vendor_directory(self):
        resolved = vendor_path("pix")
        self.assertEqual(resolved.name, "pix")
        self.assertEqual(resolved.parent.name, "vendor")
        self.assertTrue((resolved.parent.parent / "pyproject.toml").is_file())

    def test_default_registry_contains_pix2text(self):
        registry = create_default_registry()
        self.assertTrue(registry.has(DEFAULT_MODEL_ID))
        self.assertEqual(registry.model_ids(), (DEFAULT_MODEL_ID,))
        with self.assertRaises(KeyError):
            registry.create("nonexistent-model")

    def test_engine_manager_reuses_and_switches_safely(self):
        created: list[_FakeEngine] = []
        registry = EngineRegistry()
        registry.register(
            "alpha",
            lambda: created.append(_FakeEngine("alpha")) or created[-1],
        )
        registry.register(
            "beta",
            lambda: created.append(_FakeEngine("beta")) or created[-1],
        )

        manager = EngineManager(registry)
        self.assertIsNone(manager.active_model_id)

        image = Image.new("RGB", (16, 12))
        self.assertEqual(manager.recognize("alpha", image), "alpha:16x12")
        self.assertEqual(manager.recognize("alpha", image), "alpha:16x12")
        self.assertEqual(len(created), 1)
        self.assertEqual(created[0].calls, 2)
        self.assertFalse(created[0].closed)
        self.assertEqual(manager.active_model_id, "alpha")

        self.assertEqual(manager.recognize("beta", image), "beta:16x12")
        self.assertEqual(len(created), 2)
        self.assertTrue(created[0].closed)
        self.assertFalse(created[1].closed)
        self.assertEqual(manager.active_model_id, "beta")

        manager.close()
        self.assertTrue(created[1].closed)
        self.assertIsNone(manager.active_model_id)

    def test_engine_manager_preserves_state_on_recognition_failure(self):
        registry = EngineRegistry()
        engine = _FakeEngine("failing", fail=True)
        registry.register("failing", lambda: engine)
        manager = EngineManager(registry)

        with self.assertRaises(RuntimeError):
            manager.recognize("failing", Image.new("RGB", (10, 10)))
        self.assertEqual(manager.active_model_id, "failing")
        manager.close()
        self.assertTrue(engine.closed)

    def test_importing_ocr_package_does_not_eagerly_import_numpy(self):
        import subprocess
        import sys

        result = subprocess.run(
            [
                sys.executable,
                "-c",
                "import sys, mathclip.ocr; assert 'numpy' not in sys.modules",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, msg=result.stderr)
