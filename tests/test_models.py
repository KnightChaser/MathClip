import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from mathclip.models import (
    DownloadCancelled,
    ModelArtifact,
    ModelEntry,
    ModelState,
    ModelStore,
    download_model,
    load_catalog,
    validate_model_entry,
)


def _make_optional_entry(payloads: dict[str, bytes]) -> ModelEntry:
    artifacts = tuple(
        ModelArtifact(
            filename=name,
            url=f"https://example.invalid/models/{name}",
            size=len(data),
            sha256=hashlib.sha256(data).hexdigest(),
        )
        for name, data in payloads.items()
    )
    return ModelEntry(
        model_id="test-optional-model",
        display_name="Test Optional Model",
        description="Synthetic optional model for unit tests.",
        engine="fake-engine",
        bundled=False,
        repository="https://example.invalid/repo",
        revision="rev123",
        license="MIT",
        files=artifacts,
        total_size=sum(len(d) for d in payloads.values()),
        runtime="onnxruntime",
        device="cpu",
    )


class _FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *_args):
        self.close()


class ModelCatalogAndStoreTests(unittest.TestCase):
    def test_bundled_catalog_loads_and_verifies_local_vendor(self):
        entries = load_catalog()
        self.assertGreaterEqual(len(entries), 1)
        bundled = entries[0]
        self.assertTrue(bundled.bundled)
        self.assertEqual(bundled.model_id, "pix2text-mfr-1.5")

        store = ModelStore()
        self.assertIs(store.status(bundled), ModelState.BUNDLED)

    def test_rejects_unsafe_catalog_entries(self):
        base = _make_optional_entry({"weights.onnx": b"abc"})

        bad_filename = ModelEntry(
            **{
                **base.__dict__,
                "files": (
                    ModelArtifact(
                        filename="../escape.onnx",
                        url="https://example.invalid/escape.onnx",
                        size=3,
                        sha256=base.files[0].sha256,
                    ),
                ),
            }
        )
        with self.assertRaises(ValueError):
            validate_model_entry(bad_filename)

        bad_url = ModelEntry(
            **{
                **base.__dict__,
                "files": (
                    ModelArtifact(
                        filename="weights.onnx",
                        url="http://example.invalid/weights.onnx",
                        size=3,
                        sha256=base.files[0].sha256,
                    ),
                ),
            }
        )
        with self.assertRaises(ValueError):
            validate_model_entry(bad_url)

        with tempfile.TemporaryDirectory() as tmp:
            dup_path = Path(tmp) / "catalog.json"
            raw = json.loads((Path("mathclip/models/catalog.json")).read_text("utf-8"))
            dup_path.write_text(json.dumps([raw[0], raw[0]]), "utf-8")
            with self.assertRaises(ValueError):
                load_catalog(dup_path)

    def test_download_install_persists_across_store_instances_and_removes(self):
        payloads = {"model.onnx": b"onnx-bytes", "tokens.json": b"{}"}
        entry = _make_optional_entry(payloads)

        def fake_opener(url, timeout=30.0):
            name = url.rsplit("/", 1)[-1]
            return _FakeResponse(payloads[name])

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            store = ModelStore(base_dir=base)
            self.assertIs(store.status(entry), ModelState.NOT_INSTALLED)

            states = []
            progress = []
            installed = download_model(
                entry,
                store,
                on_progress=lambda d, t: progress.append((d, t)),
                on_state=states.append,
                opener=fake_opener,
            )
            self.assertTrue(installed.is_dir())
            self.assertEqual(states, [ModelState.DOWNLOADING, ModelState.VERIFYING])
            self.assertEqual(progress[-1], (entry.total_size, entry.total_size))

            # Fresh ModelStore instance simulates application restart.
            reloaded_store = ModelStore(base_dir=base)
            self.assertIs(reloaded_store.status(entry), ModelState.INSTALLED)

            # Corrupting an installed file is detected.
            (installed / "tokens.json").write_bytes(b"corrupted")
            self.assertIs(reloaded_store.status(entry), ModelState.CORRUPTED)

            # Removal cleans up and returns to NOT_INSTALLED.
            reloaded_store.remove(entry)
            self.assertIs(reloaded_store.status(entry), ModelState.NOT_INSTALLED)

    def test_sha256_mismatch_and_cancellation_do_not_install(self):
        payloads = {"model.onnx": b"good-bytes"}
        entry = _make_optional_entry(payloads)

        with tempfile.TemporaryDirectory() as tmp:
            store = ModelStore(base_dir=Path(tmp))

            with self.assertRaises(ValueError):
                download_model(
                    entry,
                    store,
                    opener=lambda _url, timeout=30.0: _FakeResponse(b"bad-bytes!"),
                )
            self.assertIs(store.status(entry), ModelState.NOT_INSTALLED)
            self.assertEqual(list(store.downloads_root.iterdir()), [])

            with self.assertRaises(DownloadCancelled):
                download_model(
                    entry,
                    store,
                    is_cancelled=lambda: True,
                    opener=lambda _url, timeout=30.0: _FakeResponse(b"good-bytes"),
                )
            self.assertIs(store.status(entry), ModelState.NOT_INSTALLED)
            self.assertEqual(list(store.downloads_root.iterdir()), [])

    def test_bundled_model_cannot_be_removed(self):
        bundled = load_catalog()[0]
        with tempfile.TemporaryDirectory() as tmp:
            store = ModelStore(base_dir=Path(tmp))
            with self.assertRaises(ValueError):
                store.remove(bundled)

    def test_verify_directory_handles_os_error_gracefully(self):
        from unittest.mock import patch

        payloads = {"model.onnx": b"onnx-bytes"}
        entry = _make_optional_entry(payloads)
        with tempfile.TemporaryDirectory() as tmp:
            store = ModelStore(base_dir=Path(tmp))
            target = store.model_dir(entry)
            target.mkdir(parents=True)
            (target / "model.onnx").write_bytes(b"onnx-bytes")

            with patch(
                "mathclip.models.store.sha256_file",
                side_effect=PermissionError("locked by antivirus"),
            ):
                self.assertFalse(store.verify_directory(entry, target))
                self.assertIs(store.status(entry), ModelState.CORRUPTED)

    def test_install_from_staging_restores_previous_version_on_replace_failure(self):
        from unittest.mock import patch

        payloads = {"model.onnx": b"onnx-bytes"}
        entry = _make_optional_entry(payloads)
        with tempfile.TemporaryDirectory() as tmp:
            store = ModelStore(base_dir=Path(tmp))
            target = store.model_dir(entry)
            target.mkdir(parents=True)
            (target / "model.onnx").write_bytes(b"onnx-bytes")

            staging = Path(tmp) / "staging"
            staging.mkdir()
            (staging / "model.onnx").write_bytes(b"onnx-bytes")

            real_replace = Path.replace

            def fail_on_staging(self_path, dst):
                if self_path == staging:
                    raise PermissionError("staging locked")
                return real_replace(self_path, dst)

            with (
                patch.object(Path, "replace", fail_on_staging),
                self.assertRaises(PermissionError),
            ):
                store.install_from_staging(entry, staging)

            self.assertIs(store.status(entry), ModelState.INSTALLED)
            self.assertTrue((target / "model.onnx").is_file())

    def test_quick_status_and_hash_cache_reuse_and_invalidation(self):
        from unittest.mock import patch

        from mathclip.models import store as store_mod

        payloads = {"model.onnx": b"0123456789"}
        entry = _make_optional_entry(payloads)
        with tempfile.TemporaryDirectory() as tmp:
            store = ModelStore(base_dir=Path(tmp))
            self.assertIs(store.quick_status(entry), ModelState.NOT_INSTALLED)

            target = store.model_dir(entry)
            target.mkdir(parents=True)
            model_file = target / "model.onnx"
            model_file.write_bytes(b"0123456789")

            self.assertIs(store.quick_status(entry), ModelState.INSTALLED)

            chunks: list[int] = []
            with patch(
                "mathclip.models.store.sha256_file",
                wraps=store_mod.sha256_file,
            ) as mock_hash:
                self.assertIs(
                    store.status(entry, on_chunk=chunks.append), ModelState.INSTALLED
                )
                self.assertEqual(mock_hash.call_count, 1)
                self.assertEqual(sum(chunks), 10)

                # Second status call must reuse the cache without re-hashing.
                self.assertIs(store.status(entry), ModelState.INSTALLED)
                self.assertEqual(mock_hash.call_count, 1)

                # Modifying the file size invalidates the cache immediately.
                model_file.write_bytes(b"corrupted-longer")
                self.assertIs(store.quick_status(entry), ModelState.CORRUPTED)
                self.assertIs(store.status(entry), ModelState.CORRUPTED)
