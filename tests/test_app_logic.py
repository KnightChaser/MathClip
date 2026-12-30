import unittest
from unittest.mock import MagicMock

from mathclip.app import ReviewWindow


class ReviewWindowLogicTests(unittest.TestCase):
    def test_open_capture_error_sets_error_status_without_crashing(self):
        window = ReviewWindow.__new__(ReviewWindow)
        window._selecting = True
        window._selector = MagicMock()
        window._selector.open.side_effect = RuntimeError("monitor mismatch")
        window._set_status = MagicMock()
        window.open_review = MagicMock()

        window._open_capture()

        self.assertFalse(window._selecting)
        window._selector.cancel.assert_called_once()
        window._set_status.assert_called_once_with(
            "Screen capture failed",
            state="error",
            tooltip="Screen capture failed. monitor mismatch",
        )
        window.open_review.assert_called_once()

    def test_status_updates_reset_state_via_set_status(self):
        window = ReviewWindow.__new__(ReviewWindow)
        window._status = MagicMock()

        window._set_status("Recognition failed", state="error", tooltip="boom")
        window._status.setProperty.assert_called_with("statusState", "error")

        window._set_status("LaTeX copied.", state="success")
        window._status.setProperty.assert_called_with("statusState", "success")

        window._set_status("Ready")
        window._status.setProperty.assert_called_with("statusState", "normal")

        # Ensure ReviewWindow only calls _status.setText inside _set_status.
        import inspect

        source = inspect.getsource(ReviewWindow)
        self.assertEqual(source.count("self._status.setText("), 1)

    def test_exit_app_waits_for_running_update_worker(self):
        window = ReviewWindow.__new__(ReviewWindow)
        window._ocr = MagicMock()
        window._ocr.isRunning.return_value = False
        window._update_worker = MagicMock()
        window._update_worker.isRunning.return_value = True
        window._app = MagicMock()
        window._set_status = MagicMock()
        window.open_review = MagicMock()

        window.exit_app()

        window._update_worker.wait.assert_called_once_with(200)
        window._ocr.shutdown.assert_not_called()
        window._app.quit.assert_not_called()
        window._set_status.assert_called_once_with(
            "Wait for the update check to finish before exiting.",
            state="busy",
        )

    def test_close_event_without_tray_shuts_down_and_quits_when_idle(self):
        from unittest.mock import patch

        window = ReviewWindow.__new__(ReviewWindow)
        window._tray = MagicMock()
        window._tray.isVisible.return_value = False
        window._ocr = MagicMock()
        window._ocr.isRunning.return_value = False
        window._update_worker = None
        window._app = MagicMock()
        event = MagicMock()

        with patch("PySide6.QtWidgets.QMainWindow.closeEvent") as super_close:
            window.closeEvent(event)

        window._ocr.shutdown.assert_called_once()
        super_close.assert_called_once_with(event)
        window._app.quit.assert_called_once()
        event.ignore.assert_not_called()

    def test_close_event_without_tray_blocks_when_ocr_running(self):
        window = ReviewWindow.__new__(ReviewWindow)
        window._tray = MagicMock()
        window._tray.isVisible.return_value = False
        window._ocr = MagicMock()
        window._ocr.isRunning.return_value = True
        window._update_worker = None
        window._app = MagicMock()
        window.exit_app = MagicMock()
        event = MagicMock()

        window.closeEvent(event)

        event.ignore.assert_called_once()
        window.exit_app.assert_called_once()
        window._app.quit.assert_not_called()

    def test_preview_title_change_emits_zoom_percentage(self):
        from mathclip.preview import FormulaPreview

        preview = FormulaPreview.__new__(FormulaPreview)
        emitted = []
        preview.zoom_changed = MagicMock()
        preview.zoom_changed.emit.side_effect = emitted.append

        preview._on_title_changed("zoom:132")
        preview._on_title_changed("ignored")
        preview._on_title_changed("zoom:bad")
        preview._on_title_changed("zoom:85")

        self.assertEqual(emitted, [132, 85])

    def test_edit_changed_debounces_without_clearing_preview_immediately(self):
        window = ReviewWindow.__new__(ReviewWindow)
        window._preview = MagicMock()
        window._preview_available = True
        window._preview_timer = MagicMock()
        window._sync_controls = MagicMock()

        window._edit_changed()

        self.assertFalse(window._preview_available)
        window._preview.show_formula.assert_not_called()
        window._preview_timer.start.assert_called_once()
        window._sync_controls.assert_called_once()

    def test_model_manager_refresh_preserves_verifying_state(self):
        from mathclip.models import ModelState, load_catalog
        from mathclip.ui.model_manager import ModelManagerDialog

        optional = next(e for e in load_catalog() if not e.bundled)
        dialog = ModelManagerDialog.__new__(ModelManagerDialog)
        dialog._catalog = (optional,)
        dialog._store = MagicMock()
        dialog._store.status.return_value = ModelState.NOT_INSTALLED
        dialog._worker = MagicMock()
        dialog._worker.isRunning.return_value = True
        dialog._active_download_id = optional.model_id
        dialog._active_download_state = ModelState.DOWNLOADING
        dialog._status = MagicMock()
        row = {
            "status": MagicMock(),
            "install": MagicMock(),
            "cancel": MagicMock(),
            "remove": MagicMock(),
        }
        dialog._rows = {optional.model_id: row}

        dialog._on_state_changed(optional.model_id, ModelState.VERIFYING)
        dialog._refresh_rows()

        row["status"].setText.assert_called_with("Verifying…")

    def test_model_display_name_resolves_from_catalog_with_fallback(self):
        from mathclip.models import load_catalog
        from mathclip.ocr import DEFAULT_MODEL_ID

        window = ReviewWindow.__new__(ReviewWindow)
        window._catalog = load_catalog()

        self.assertEqual(
            window._model_display_name(DEFAULT_MODEL_ID), "Pix2Text MFR 1.5"
        )
        self.assertEqual(window._model_display_name("unknown-id"), "unknown-id")

    def test_startup_lock_blocks_capture_and_open_until_finish_startup(self):
        from mathclip.models import ModelState, load_catalog
        from mathclip.ocr import DEFAULT_MODEL_ID
        from mathclip.ui import StartupResult

        window = ReviewWindow.__new__(ReviewWindow)
        window._startup_ready = False
        window._selecting = False
        window._ocr = MagicMock()
        window._ocr.isRunning.return_value = False
        window._copying_preview = False
        window._catalog = load_catalog()
        window._settings = MagicMock(selected_model_id=DEFAULT_MODEL_ID)
        window._settings_store = MagicMock()
        window._refresh_model_selector = MagicMock()
        window._set_status = MagicMock()
        window._sync_controls = MagicMock()
        window._tray = MagicMock()
        central = MagicMock()
        window.centralWidget = MagicMock(return_value=central)
        window.showNormal = MagicMock()
        window.raise_ = MagicMock()
        window.activateWindow = MagicMock()
        window.hide = MagicMock()

        window.capture()
        window.open_review()
        window.hide.assert_not_called()
        window.showNormal.assert_not_called()

        result = StartupResult(
            active_model_id=DEFAULT_MODEL_ID,
            model_states={DEFAULT_MODEL_ID: ModelState.BUNDLED},
            fallback_occurred=False,
            preload_error=None,
        )
        window.finish_startup(result)

        self.assertTrue(window._startup_ready)
        central.setEnabled.assert_called_once_with(True)
        window._tray.show.assert_called_once()
        window.open_review()
        window.showNormal.assert_called_once()

    def test_startup_worker_verifies_models_and_preloads_engine(self):
        from mathclip.models import ModelState, load_catalog
        from mathclip.ocr import DEFAULT_MODEL_ID
        from mathclip.ui import StartupWorker

        catalog = load_catalog()
        store = MagicMock()
        store.quick_status.side_effect = lambda e: (
            ModelState.BUNDLED if e.bundled else ModelState.NOT_INSTALLED
        )

        def fake_status(entry, *, on_chunk=None):
            if on_chunk is not None:
                on_chunk(entry.total_size)
            return ModelState.BUNDLED

        store.status.side_effect = fake_status
        engine_manager = MagicMock()

        worker = StartupWorker.__new__(StartupWorker)
        worker._catalog = catalog
        worker._store = store
        worker._engine_manager = engine_manager
        worker._requested_model_id = DEFAULT_MODEL_ID
        worker._default_model_id = DEFAULT_MODEL_ID
        progress_events = []
        completed_events = []
        worker.progress = MagicMock()
        worker.progress.emit.side_effect = lambda pct, msg: progress_events.append(
            (pct, msg)
        )
        worker.completed = MagicMock()
        worker.completed.emit.side_effect = completed_events.append

        worker.run()

        engine_manager.get_engine.assert_called_once_with(DEFAULT_MODEL_ID)
        self.assertEqual(len(completed_events), 1)
        result = completed_events[0]
        self.assertEqual(result.active_model_id, DEFAULT_MODEL_ID)
        self.assertFalse(result.fallback_occurred)
        self.assertIsNone(result.preload_error)
        percentages = [pct for pct, _ in progress_events]
        self.assertEqual(percentages, sorted(percentages))
        self.assertGreaterEqual(percentages[-1], 90)


if __name__ == "__main__":
    unittest.main()
