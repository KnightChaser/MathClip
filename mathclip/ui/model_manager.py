"""Model Manager dialog for installing, verifying, repairing, and removing models."""

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ..models import ModelDownloadWorker, ModelEntry, ModelState, ModelStore

_STATE_LABELS = {
    ModelState.BUNDLED: "Bundled",
    ModelState.NOT_INSTALLED: "Not installed",
    ModelState.DOWNLOADING: "Downloading…",
    ModelState.VERIFYING: "Verifying…",
    ModelState.INSTALLED: "Installed",
    ModelState.CORRUPTED: "Corrupted",
}


def _format_size(num_bytes: int) -> str:
    return f"{num_bytes / (1024 * 1024):.1f} MB"


class ModelManagerDialog(QDialog):
    """Dialog for managing bundled and optional downloadable OCR models."""

    models_changed = Signal()

    def __init__(
        self,
        catalog: tuple[ModelEntry, ...],
        store: ModelStore,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Model Manager")
        self.resize(640, 480)
        self.setMinimumSize(520, 380)
        self._catalog = catalog
        self._store = store
        self._worker: ModelDownloadWorker | None = None
        self._active_download_id: str | None = None
        self._active_download_state: ModelState | None = None
        self._rows: dict[str, dict[str, QWidget]] = {}

        scroll = QScrollArea(self)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidgetResizable(True)
        container = QWidget()
        self._cards_layout = QVBoxLayout(container)
        self._cards_layout.setSpacing(10)

        for entry in self._catalog:
            self._cards_layout.addWidget(self._build_row(entry))
        self._cards_layout.addStretch()
        scroll.setWidget(container)

        self._progress = QProgressBar(self)
        self._progress.setVisible(False)
        self._status = QLabel("Manage local and optional OCR models.", self)
        self._status.setObjectName("secondaryText")
        self._status.setWordWrap(True)

        close_button = QPushButton("Close", self)
        close_button.clicked.connect(self.close)
        footer = QHBoxLayout()
        footer.addWidget(self._status, 1)
        footer.addWidget(close_button)

        layout = QVBoxLayout(self)
        layout.addWidget(scroll, 1)
        layout.addWidget(self._progress)
        layout.addLayout(footer)

        self._refresh_rows()

    def _build_row(self, entry: ModelEntry) -> QFrame:
        card = QFrame(self)
        card.setObjectName("modelCard")
        card.setFrameShape(QFrame.Shape.StyledPanel)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(6)

        header = QHBoxLayout()
        title = QLabel(entry.display_name, card)
        title.setObjectName("sectionHeading")
        status_label = QLabel(card)
        status_label.setObjectName("statusBadge")
        header.addWidget(title)
        header.addStretch()
        header.addWidget(status_label)

        desc = QLabel(entry.description, card)
        desc.setWordWrap(True)

        meta = QLabel(
            f"Size: {_format_size(entry.total_size)}  ·  License: {entry.license}  ·  "
            f'<a href="{entry.repository}">Source</a>',
            card,
        )
        meta.setObjectName("secondaryText")
        meta.setOpenExternalLinks(True)

        actions = QHBoxLayout()
        actions.addStretch()
        install_btn = QPushButton("Install", card)
        install_btn.setObjectName("primaryButton")
        install_btn.clicked.connect(lambda: self._start_download(entry))
        cancel_btn = QPushButton("Cancel", card)
        cancel_btn.clicked.connect(self._cancel_download)
        remove_btn = QPushButton("Remove", card)
        remove_btn.clicked.connect(lambda: self._remove_model(entry))
        actions.addWidget(install_btn)
        actions.addWidget(cancel_btn)
        actions.addWidget(remove_btn)

        layout.addLayout(header)
        layout.addWidget(desc)
        layout.addWidget(meta)
        layout.addLayout(actions)

        self._rows[entry.model_id] = {
            "status": status_label,
            "install": install_btn,
            "cancel": cancel_btn,
            "remove": remove_btn,
        }
        return card

    def _refresh_rows(self) -> None:
        downloading = self._worker is not None and self._worker.isRunning()
        for entry in self._catalog:
            widgets = self._rows[entry.model_id]
            state = self._store.status(entry)
            if downloading and self._active_download_id == entry.model_id:
                state = self._active_download_state or ModelState.DOWNLOADING
            widgets["status"].setText(_STATE_LABELS[state])

            install_btn: QPushButton = widgets["install"]  # type: ignore[assignment]
            cancel_btn: QPushButton = widgets["cancel"]  # type: ignore[assignment]
            remove_btn: QPushButton = widgets["remove"]  # type: ignore[assignment]

            if entry.bundled:
                install_btn.setVisible(False)
                cancel_btn.setVisible(False)
                remove_btn.setVisible(False)
                continue

            is_this_downloading = (
                downloading and self._active_download_id == entry.model_id
            )
            install_btn.setVisible(
                state in {ModelState.NOT_INSTALLED, ModelState.CORRUPTED}
            )
            install_btn.setText(
                "Repair" if state == ModelState.CORRUPTED else "Install"
            )
            install_btn.setEnabled(not downloading)
            cancel_btn.setVisible(is_this_downloading)
            cancel_btn.setEnabled(is_this_downloading)
            remove_btn.setVisible(state in {ModelState.INSTALLED, ModelState.CORRUPTED})
            remove_btn.setEnabled(not downloading)

    def _start_download(self, entry: ModelEntry) -> None:
        if self._worker is not None and self._worker.isRunning():
            return
        self._active_download_id = entry.model_id
        self._active_download_state = ModelState.DOWNLOADING
        self._progress.setRange(0, entry.total_size)
        self._progress.setValue(0)
        self._progress.setVisible(True)
        self._status.setText(f"Downloading {entry.display_name}…")

        worker = ModelDownloadWorker(entry, self._store, self)
        worker.progress.connect(self._on_progress)
        worker.state_changed.connect(self._on_state_changed)
        worker.completed.connect(self._on_completed)
        worker.failed.connect(self._on_failed)
        worker.cancelled.connect(self._on_cancelled)
        worker.finished.connect(self._on_finished)
        self._worker = worker
        worker.start()
        self._refresh_rows()

    def _cancel_download(self) -> None:
        if self._worker is not None and self._worker.isRunning():
            self._status.setText("Cancelling download…")
            self._worker.cancel()

    def _on_progress(self, model_id: str, downloaded: int, total: int) -> None:
        if model_id == self._active_download_id:
            self._progress.setRange(0, max(1, total))
            self._progress.setValue(min(downloaded, total))

    def _on_state_changed(self, model_id: str, state: ModelState) -> None:
        if model_id == self._active_download_id:
            self._active_download_state = state
        if model_id in self._rows:
            self._rows[model_id]["status"].setText(_STATE_LABELS[state])
            if state == ModelState.VERIFYING:
                self._status.setText("Verifying SHA-256 checksums…")

    def _on_completed(self, model_id: str, _path: str) -> None:
        self._status.setText(f"Installed {model_id} and verified SHA-256 checksums.")
        self.models_changed.emit()

    def _on_failed(self, _model_id: str, message: str) -> None:
        self._status.setText(message)
        QMessageBox.warning(self, "Model download failed", message)

    def _on_cancelled(self, _model_id: str) -> None:
        self._status.setText("Model download cancelled.")

    def _on_finished(self) -> None:
        self._active_download_id = None
        self._active_download_state = None
        self._progress.setVisible(False)
        self._worker = None
        self._refresh_rows()

    def _remove_model(self, entry: ModelEntry) -> None:
        answer = QMessageBox.question(
            self,
            "Remove model?",
            f"Remove {entry.display_name} from local storage?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self._store.remove(entry)
            self._status.setText(f"Removed {entry.display_name}.")
            self._refresh_rows()
            self.models_changed.emit()
        except Exception as error:
            QMessageBox.warning(self, "Remove failed", str(error))

    def closeEvent(self, event) -> None:
        if self._worker is not None and self._worker.isRunning():
            QMessageBox.information(
                self,
                "Download in progress",
                "Cancel or wait for the active model download before closing.",
            )
            event.ignore()
            return
        super().closeEvent(event)
