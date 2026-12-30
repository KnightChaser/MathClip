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


if __name__ == "__main__":
    unittest.main()
