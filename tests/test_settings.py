import tempfile
import unittest
from pathlib import Path

from mathclip.models import ModelStore, load_catalog
from mathclip.ocr import DEFAULT_MODEL_ID, create_catalog_registry
from mathclip.settings import AppSettings, SettingsStore


class SettingsAndCatalogRegistryTests(unittest.TestCase):
    def test_settings_store_persists_and_falls_back_on_corrupt_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "settings.json"
            store = SettingsStore(path)

            defaults = store.load()
            self.assertEqual(defaults.selected_model_id, DEFAULT_MODEL_ID)
            self.assertEqual(defaults.theme, "system")

            store.save(
                AppSettings(selected_model_id="pp-formulanet-plus-m", theme="dark")
            )
            loaded = store.load()
            self.assertEqual(loaded.selected_model_id, "pp-formulanet-plus-m")
            self.assertEqual(loaded.theme, "dark")

            path.write_text("{not-valid-json", "utf-8")
            recovered = store.load()
            self.assertEqual(recovered.selected_model_id, DEFAULT_MODEL_ID)
            self.assertEqual(recovered.theme, "system")

    def test_catalog_registry_blocks_uninstalled_optional_models(self):
        catalog = load_catalog()
        with tempfile.TemporaryDirectory() as tmp:
            store = ModelStore(base_dir=Path(tmp))
            registry = create_catalog_registry(catalog, store)
            self.assertTrue(registry.has(DEFAULT_MODEL_ID))
            self.assertTrue(registry.has("pp-formulanet-plus-m"))

            with self.assertRaises(RuntimeError):
                registry.create("pp-formulanet-plus-m")

    def test_settings_store_cleans_up_temp_file_on_replace_error(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "settings.json"
            store = SettingsStore(path)
            with (
                patch.object(Path, "replace", side_effect=OSError("disk locked")),
                self.assertRaises(OSError),
            ):
                store.save(AppSettings(theme="dark"))

            self.assertEqual(list(Path(tmp).glob("settings-*.tmp")), [])
