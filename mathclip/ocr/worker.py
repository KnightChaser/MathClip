"""Background Qt worker for sequential offline OCR execution."""

import time

from PySide6.QtCore import QThread, Signal

from .base import OCRRequest, OCRResult
from .manager import EngineManager
from .preprocessing import preprocess_image


class OCRWorker(QThread):
    """Executes OCR requests off the GUI thread using an EngineManager."""

    recognized = Signal(object)
    failed = Signal(int, str)

    def __init__(self, manager: EngineManager, parent=None) -> None:
        super().__init__(parent)
        self._manager = manager
        self._request: OCRRequest | None = None

    def submit(self, request: OCRRequest) -> bool:
        if self.isRunning():
            return False
        self._request = request
        self.start()
        return True

    def run(self) -> None:
        request = self._request
        self._request = None
        if request is None:
            return
        try:
            processed = preprocess_image(request.image, request.preprocessing)
            started = time.perf_counter()
            latex = self._manager.recognize(request.model_id, processed)
            elapsed = time.perf_counter() - started
            self.recognized.emit(
                OCRResult(
                    request_id=request.request_id,
                    model_id=request.model_id,
                    latex=latex,
                    elapsed_seconds=elapsed,
                )
            )
        except Exception as error:
            self.failed.emit(request.request_id, f"OCR failed. {error}")

    def shutdown(self) -> None:
        if not self.isRunning():
            self._manager.close()
