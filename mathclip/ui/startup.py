"""Startup loading window and background initialization worker."""

from dataclasses import dataclass

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ..models import ModelEntry, ModelState, ModelStore
from ..ocr import EngineManager
from ..version import APP_NAME, APP_VERSION


@dataclass(frozen=True)
class StartupResult:
    """Outcome of asynchronous application startup."""

    active_model_id: str
    model_states: dict[str, ModelState]
    fallback_occurred: bool
    preload_error: str | None = None


class StartupLoadingWindow(QWidget):
    """Frameless progress splash displayed while MathClip initializes."""

    def __init__(self, icon: QIcon, parent=None) -> None:
        super().__init__(
            parent,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Dialog,
        )
        self._closable = False
        self.setWindowTitle(f"Starting {APP_NAME}")
        self.setWindowIcon(icon)
        self.setFixedSize(480, 168)

        card = QFrame(self)
        card.setObjectName("modelCard")

        icon_label = QLabel(card)
        icon_label.setPixmap(icon.pixmap(48, 48))
        icon_label.setFixedSize(52, 52)

        title = QLabel(APP_NAME, card)
        title.setObjectName("sectionHeading")
        title.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        version = QLabel(f"v{APP_VERSION}", card)
        version.setObjectName("statusBadge")
        version.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

        title_row = QHBoxLayout()
        title_row.setSpacing(8)
        title_row.addWidget(title, 0, Qt.AlignmentFlag.AlignVCenter)
        title_row.addWidget(version, 0, Qt.AlignmentFlag.AlignVCenter)
        title_row.addStretch()

        subtitle = QLabel("Loading components…", card)

        self._message = QLabel("Starting MathClip…", card)
        self._message.setObjectName("secondaryText")
        self._message.setWordWrap(False)

        text_col = QVBoxLayout()
        text_col.setSpacing(3)
        text_col.addLayout(title_row)
        text_col.addWidget(subtitle)
        text_col.addWidget(self._message)
        text_col.addStretch()

        top = QHBoxLayout()
        top.setSpacing(14)
        top.addWidget(icon_label, 0, Qt.AlignmentFlag.AlignTop)
        top.addLayout(text_col, 1)

        self._progress = QProgressBar(card)
        self._progress.setRange(0, 100)
        self._progress.setValue(0)
        self._progress.setTextVisible(True)
        self._progress.setFixedHeight(20)

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(20, 18, 20, 18)
        card_layout.setSpacing(12)
        card_layout.addLayout(top)
        card_layout.addWidget(self._progress)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(card)

        self._center_on_screen()

    def _center_on_screen(self) -> None:
        screen = QApplication.primaryScreen()
        if screen is None:
            return
        geo = screen.availableGeometry()
        self.move(
            geo.x() + (geo.width() - self.width()) // 2,
            geo.y() + (geo.height() - self.height()) // 2,
        )

    def set_progress(self, percent: int, message: str) -> None:
        clamped = max(0, min(100, int(percent)))
        self._progress.setValue(clamped)
        avail = max(240, self._message.width() or 360)
        elided = self._message.fontMetrics().elidedText(
            message, Qt.TextElideMode.ElideRight, avail
        )
        self._message.setText(elided)

    def finish_and_close(self) -> None:
        self._closable = True
        self.close()

    def closeEvent(self, event) -> None:
        if not self._closable:
            event.ignore()
            return
        super().closeEvent(event)


class StartupWorker(QThread):
    """Verifies local models and pre-warms the active ONNX OCR engine off-thread."""

    progress = Signal(int, str)
    completed = Signal(object)

    def __init__(
        self,
        catalog: tuple[ModelEntry, ...],
        store: ModelStore,
        engine_manager: EngineManager,
        requested_model_id: str,
        default_model_id: str,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._catalog = catalog
        self._store = store
        self._engine_manager = engine_manager
        self._requested_model_id = requested_model_id
        self._default_model_id = default_model_id

    def run(self) -> None:
        try:
            self._run_startup()
        except Exception as error:
            self.completed.emit(
                StartupResult(
                    active_model_id=self._default_model_id,
                    model_states={},
                    fallback_occurred=self._requested_model_id
                    != self._default_model_id,
                    preload_error=f"Startup initialization failed. {error}",
                )
            )

    def _run_startup(self) -> None:
        self.progress.emit(5, "Checking local model files…")
        entries_to_verify: list[ModelEntry] = []
        total_bytes = 0
        for entry in self._catalog:
            quick = self._store.quick_status(entry)
            if quick in {ModelState.BUNDLED, ModelState.INSTALLED}:
                entries_to_verify.append(entry)
                total_bytes += entry.total_size

        self.progress.emit(10, "Verifying model integrity…")
        model_states: dict[str, ModelState] = {}
        verified_bytes = 0
        last_pct = 10

        for entry in self._catalog:
            if entry not in entries_to_verify:
                model_states[entry.model_id] = self._store.quick_status(entry)
                continue

            status_text = f"Verifying {entry.display_name}…"
            self.progress.emit(last_pct, status_text)

            def on_chunk(chunk_len: int, label: str = status_text) -> None:
                nonlocal verified_bytes, last_pct
                verified_bytes += chunk_len
                if total_bytes > 0:
                    pct = 10 + int(min(1.0, verified_bytes / total_bytes) * 55)
                    if pct > last_pct:
                        last_pct = pct
                        self.progress.emit(pct, label)

            model_states[entry.model_id] = self._store.status(entry, on_chunk=on_chunk)

        active_model_id = self._default_model_id
        if model_states.get(self._requested_model_id) in {
            ModelState.BUNDLED,
            ModelState.INSTALLED,
        }:
            active_model_id = self._requested_model_id
        fallback_occurred = active_model_id != self._requested_model_id

        active_entry = next(
            (e for e in self._catalog if e.model_id == active_model_id), None
        )
        active_name = (
            active_entry.display_name if active_entry is not None else active_model_id
        )

        self.progress.emit(70, f"Loading {active_name}…")
        preload_error: str | None = None
        if model_states.get(active_model_id) in {
            ModelState.BUNDLED,
            ModelState.INSTALLED,
        }:
            try:
                self._engine_manager.get_engine(active_model_id)
            except Exception as error:
                preload_error = f"Could not preload {active_name}. {error}"

        self.progress.emit(90, "Preparing formula preview…")
        self.completed.emit(
            StartupResult(
                active_model_id=active_model_id,
                model_states=model_states,
                fallback_occurred=fallback_occurred,
                preload_error=preload_error,
            )
        )
