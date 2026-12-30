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


if __name__ == "__main__":
    unittest.main()
