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


if __name__ == "__main__":
    unittest.main()
