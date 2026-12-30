"""MathClip review window, tray commands, and capture-to-copy coordination."""

import ctypes
import sys
from ctypes import wintypes
from pathlib import Path

from PIL.ImageQt import ImageQt
from PySide6.QtCore import (
    QAbstractNativeEventFilter,
    QPointF,
    QRectF,
    Qt,
    QTimer,
    QUrl,
    Signal,
)
from PySide6.QtGui import (
    QDesktopServices,
    QFontDatabase,
    QIcon,
    QPainter,
    QPixmap,
)
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSlider,
    QSplitter,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from .capture import DesktopSelection, enable_per_monitor_dpi
from .latex import format_latex_multiline
from .models import ModelState, ModelStore, load_catalog
from .ocr import (
    DEFAULT_MODEL_ID,
    EngineManager,
    OCRRequest,
    OCRWorker,
    PreprocessingOptions,
    create_catalog_registry,
    preprocess_image,
)
from .outputs import UnicodeFidelity, to_markdown, to_unicode
from .preview import FormulaPreview
from .settings import SettingsStore
from .ui import AboutDialog, ModelManagerDialog, apply_theme
from .updater import UpdateCheckResult, UpdateCheckWorker, UpdateStatus
from .version import APP_NAME, APP_VERSION

_USER32 = ctypes.windll.user32
_HOTKEY = 0x4D43
_WM_HOTKEY = 0x0312


class CaptureHotkey(QAbstractNativeEventFilter):
    def __init__(self, capture):
        super().__init__()
        self.capture = capture

    def nativeEventFilter(self, event_type, message):
        if bytes(event_type) in (b"windows_dispatcher_MSG", b"windows_generic_MSG"):
            value = wintypes.MSG.from_address(int(message))
            if value.message == _WM_HOTKEY and value.wParam == _HOTKEY:
                QTimer.singleShot(0, self.capture)
                return True, 0
        return False, 0


class _OriginalView(QWidget):
    zoom_changed = Signal(int)

    def __init__(self):
        super().__init__()
        self.setObjectName("originalView")
        self.setAccessibleName("Original formula image")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._original = QPixmap()
        self._fit_mode = True
        self._scale = 1.0
        self._pan = QPointF(0.0, 0.0)
        self._drag_start = None

    def set_image(self, image, *, preserve_view: bool = False):
        self._original = QPixmap.fromImage(ImageQt(image))
        if preserve_view and not self._fit_mode:
            self._clamp_pan()
            self._update_cursor()
            self.update()
            return
        self.reset_fit()

    def reset_fit(self):
        self._fit_mode = True
        self._pan = QPointF(0.0, 0.0)
        self._scale = self._fit_scale()
        self._update_cursor()
        self.zoom_changed.emit(round(self._scale * 100))
        self.update()

    def zoom_in(self):
        self._set_manual_scale(self._current_scale() * 1.15)

    def zoom_out(self):
        self._set_manual_scale(self._current_scale() / 1.15)

    def _fit_scale(self) -> float:
        if self._original.isNull() or self.width() <= 0 or self.height() <= 0:
            return 1.0
        return min(
            self.width() / max(1, self._original.width()),
            self.height() / max(1, self._original.height()),
            1.0,
        )

    def _current_scale(self) -> float:
        return self._fit_scale() if self._fit_mode else self._scale

    def _set_manual_scale(self, new_scale: float) -> None:
        if self._original.isNull():
            return
        self._fit_mode = False
        self._scale = max(0.25, min(4.0, new_scale))
        self._clamp_pan()
        self._update_cursor()
        self.zoom_changed.emit(round(self._scale * 100))
        self.update()

    def _clamp_pan(self) -> None:
        if self._original.isNull():
            self._pan = QPointF(0.0, 0.0)
            return
        scale = self._current_scale()
        max_x = max(0.0, (self._original.width() * scale - self.width()) / 2.0)
        max_y = max(0.0, (self._original.height() * scale - self.height()) / 2.0)
        self._pan.setX(max(-max_x, min(max_x, self._pan.x())))
        self._pan.setY(max(-max_y, min(max_y, self._pan.y())))

    def _update_cursor(self) -> None:
        if self._original.isNull():
            self.unsetCursor()
            return
        scale = self._current_scale()
        pannable = (
            self._original.width() * scale > self.width() + 1
            or self._original.height() * scale > self.height() + 1
        )
        if pannable:
            self.setCursor(Qt.CursorShape.OpenHandCursor)
        else:
            self.unsetCursor()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._fit_mode:
            self._scale = self._fit_scale()
            self.zoom_changed.emit(round(self._scale * 100))
        else:
            self._clamp_pan()
        self._update_cursor()
        self.update()

    def wheelEvent(self, event):
        if self._original.isNull():
            return
        factor = 1.15 if event.angleDelta().y() > 0 else 1 / 1.15
        self._set_manual_scale(self._current_scale() * factor)
        event.accept()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and not self._original.isNull():
            self._drag_start = event.position()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()

    def mouseMoveEvent(self, event):
        if self._drag_start is not None:
            delta = event.position() - self._drag_start
            self._drag_start = event.position()
            self._pan += delta
            self._clamp_pan()
            self.update()
            event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self._drag_start is not None:
            self._drag_start = None
            self._update_cursor()
            event.accept()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        if self._original.isNull():
            painter.drawText(
                self.rect(),
                Qt.AlignmentFlag.AlignCenter,
                "The selected image will appear here.",
            )
            return
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        scale = self._current_scale()
        w = self._original.width() * scale
        h = self._original.height() * scale
        x = (self.width() - w) / 2.0 + self._pan.x()
        y = (self.height() - h) / 2.0 + self._pan.y()
        painter.drawPixmap(
            QRectF(x, y, w, h), self._original, QRectF(self._original.rect())
        )


class _AdjustmentsDialog(QDialog):
    def __init__(self, image, initial_options, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Retry with adjustments")
        self.resize(760, 520)
        self.setMinimumSize(600, 420)
        self._source = image.copy()

        self._original_view = _OriginalView()
        self._original_view.setMinimumSize(0, 0)
        self._original_view.set_image(self._source)
        self._processed_view = _OriginalView()
        self._processed_view.setMinimumSize(0, 0)

        previews = QSplitter(Qt.Orientation.Horizontal)
        previews.setChildrenCollapsible(False)
        previews.setHandleWidth(8)
        previews.addWidget(
            ReviewWindow._panel(
                "Original",
                self._original_view,
                zoom_target=self._original_view,
                side="left",
            )
        )
        previews.addWidget(
            ReviewWindow._panel(
                "Processed",
                self._processed_view,
                zoom_target=self._processed_view,
                side="right",
            )
        )
        previews.setStretchFactor(0, 1)
        previews.setStretchFactor(1, 1)
        previews.setSizes([360, 360])

        self._contrast_slider, self._contrast_label, contrast_row = self._make_slider(
            50, 250, initial_options.contrast, "%"
        )
        self._brightness_slider, self._brightness_label, brightness_row = (
            self._make_slider(50, 150, initial_options.brightness, "%")
        )
        self._padding_slider, self._padding_label, padding_row = self._make_slider(
            0, 64, initial_options.padding, " px"
        )

        self._invert = QCheckBox("Invert colors")
        self._invert.setChecked(initial_options.invert)
        self._grayscale = QCheckBox("Grayscale")
        self._grayscale.setChecked(initial_options.grayscale)
        self._auto_contrast = QCheckBox("Auto contrast")
        self._auto_contrast.setChecked(initial_options.auto_contrast)
        self._auto_crop = QCheckBox("Auto crop")
        self._auto_crop.setChecked(initial_options.auto_crop)

        for widget in (
            self._contrast_slider,
            self._brightness_slider,
            self._padding_slider,
        ):
            widget.valueChanged.connect(self._refresh_preview)
        for checkbox in (
            self._invert,
            self._grayscale,
            self._auto_contrast,
            self._auto_crop,
        ):
            checkbox.toggled.connect(self._refresh_preview)

        form = QFormLayout()
        form.setVerticalSpacing(8)
        form.setHorizontalSpacing(12)
        form.addRow("Contrast", contrast_row)
        form.addRow("Brightness", brightness_row)
        form.addRow("Padding", padding_row)

        toggles = QHBoxLayout()
        toggles.addWidget(self._invert)
        toggles.addWidget(self._grayscale)
        toggles.addWidget(self._auto_contrast)
        toggles.addWidget(self._auto_crop)
        toggles.addStretch()

        reset_button = QPushButton("Reset adjustments")
        reset_button.clicked.connect(self._reset)
        cancel_button = QPushButton("Cancel")
        cancel_button.clicked.connect(self.reject)
        retry_button = QPushButton("Retry OCR")
        retry_button.setObjectName("primaryButton")
        retry_button.setDefault(True)
        retry_button.clicked.connect(self.accept)

        separator = QFrame(self)
        separator.setObjectName("sectionSeparator")
        separator.setFixedHeight(1)

        buttons = QHBoxLayout()
        buttons.addWidget(reset_button)
        buttons.addStretch()
        buttons.addWidget(cancel_button)
        buttons.addWidget(retry_button)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(10)
        layout.addWidget(previews, 1)
        layout.addLayout(form)
        layout.addLayout(toggles)
        layout.addWidget(separator)
        layout.addLayout(buttons)

        self._refresh_preview()

    @staticmethod
    def _make_slider(minimum, maximum, value, suffix):
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setRange(minimum, maximum)
        slider.setValue(value)
        label = QLabel(f"{value}{suffix}")
        label.setObjectName("secondaryText")
        label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        label.setFixedWidth(48)
        slider.valueChanged.connect(lambda v: label.setText(f"{v}{suffix}"))
        row = QWidget()
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.addWidget(slider, 1)
        row_layout.addWidget(label)
        return slider, label, row

    def options(self) -> PreprocessingOptions:
        return PreprocessingOptions(
            contrast=self._contrast_slider.value(),
            brightness=self._brightness_slider.value(),
            padding=self._padding_slider.value(),
            invert=self._invert.isChecked(),
            grayscale=self._grayscale.isChecked(),
            auto_contrast=self._auto_contrast.isChecked(),
            auto_crop=self._auto_crop.isChecked(),
        )

    def _reset(self):
        defaults = PreprocessingOptions()
        self._contrast_slider.setValue(defaults.contrast)
        self._brightness_slider.setValue(defaults.brightness)
        self._padding_slider.setValue(defaults.padding)
        self._invert.setChecked(defaults.invert)
        self._grayscale.setChecked(defaults.grayscale)
        self._auto_contrast.setChecked(defaults.auto_contrast)
        self._auto_crop.setChecked(defaults.auto_crop)

    def _refresh_preview(self):
        processed = preprocess_image(self._source, self.options())
        self._processed_view.set_image(processed, preserve_view=True)


class ReviewWindow(QMainWindow):
    def __init__(self, app):
        super().__init__()
        self._app = app
        self._selecting = False
        self._was_visible = False
        self._captured_image = None
        self._ocr_request_id = 0
        self._catalog = load_catalog()
        self._model_store = ModelStore()
        self._settings_store = SettingsStore()
        self._settings = self._settings_store.load()
        self._active_model_id = self._resolve_initial_model_id()
        self._last_preprocessing = PreprocessingOptions()
        self._raw = ""
        self._preview_available = False
        self._copying_preview = False
        self._clipboard_request = 0
        self.setWindowTitle("MathClip")
        self.resize(900, 620)
        self.setMinimumSize(650, 480)
        self._selector = DesktopSelection(self)
        self._selector.selected.connect(self._handle_capture)
        self._selector.cancelled.connect(self._capture_cancelled)
        self._engine_manager = EngineManager(
            create_catalog_registry(self._catalog, self._model_store)
        )
        self._ocr = OCRWorker(self._engine_manager, self)
        self._ocr.recognized.connect(self._recognized)
        self._ocr.failed.connect(self._failed)
        self._ocr.finished.connect(self._sync_controls)

        icon = QIcon(str(Path(__file__).with_name("assets") / "mathclip.ico"))
        app.setWindowIcon(icon)
        self.setWindowIcon(icon)
        self._capture = QPushButton("Capture area")
        self._capture.setObjectName("primaryButton")
        self._capture.setToolTip("Capture a formula from screen (Ctrl+Alt+M)")
        self._capture.clicked.connect(self.capture)
        self._retry = QPushButton("Retry")
        self._retry.setToolTip("Retry OCR on the current capture")
        self._retry.clicked.connect(self.retry_ocr)
        self._retry_adjusted = QPushButton("Adjust…")
        self._retry_adjusted.setAccessibleName("Retry with adjustments")
        self._retry_adjusted.setToolTip(
            "Retry OCR with image preprocessing adjustments"
        )
        self._retry_adjusted.clicked.connect(self.retry_with_adjustments)
        self._model_selector = QComboBox()
        self._model_selector.setAccessibleName("OCR model")
        self._model_selector.setMinimumWidth(180)
        self._model_selector.currentIndexChanged.connect(self._model_selected)
        self._manage_models = QPushButton("Models…")
        self._manage_models.setToolTip("Install or remove optional OCR models")
        self._manage_models.clicked.connect(self.open_model_manager)
        self._theme_selector = QComboBox()
        self._theme_selector.setAccessibleName("Appearance theme")
        self._theme_selector.setToolTip("Appearance mode")
        for label, mode in (("System", "system"), ("Light", "light"), ("Dark", "dark")):
            self._theme_selector.addItem(label, mode)
        theme_index = max(0, self._theme_selector.findData(self._settings.theme))
        self._theme_selector.setCurrentIndex(theme_index)
        self._theme_selector.currentIndexChanged.connect(self._theme_selected)
        self._about_button = QPushButton("About")
        self._about_button.setToolTip("About MathClip and updates")
        self._about_button.clicked.connect(self.open_about)
        self._reset = QPushButton("Reset to OCR")
        self._reset.clicked.connect(lambda: self._editor.setPlainText(self._raw))
        self._copy = QPushButton("Copy LaTeX")
        self._copy.setObjectName("primaryButton")
        self._copy.clicked.connect(self._copy_latex)
        self._copy_unicode_button = QPushButton("Copy Unicode")
        self._copy_unicode_button.clicked.connect(self._copy_unicode)
        self._copy_inline = QPushButton("Copy Markdown inline")
        self._copy_inline.clicked.connect(lambda: self._copy_markdown(block=False))
        self._copy_block = QPushButton("Copy Markdown block")
        self._copy_block.clicked.connect(lambda: self._copy_markdown(block=True))
        self._text_copy_buttons = (
            self._copy,
            self._copy_unicode_button,
            self._copy_inline,
            self._copy_block,
        )
        self._copy_image = QPushButton("Copy image")
        self._copy_image.setAccessibleName("Copy rendered image")
        self._copy_image.setEnabled(False)
        self._copy_image.clicked.connect(self._copy_rendered_image)
        self._editor = QPlainTextEdit()
        self._editor.setObjectName("latexEditor")
        self._editor.setAccessibleName("LaTeX source")
        self._editor.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        self._editor.setPlaceholderText(
            "Capture a formula to transcribe it, or type LaTeX."
        )
        font = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        available_families = set(QFontDatabase.families())
        for family in ("Cascadia Mono", "Consolas"):
            if family in available_families:
                font.setFamily(family)
                break
        font.setPointSizeF(10.5)
        self._editor.setFont(font)
        self._original = _OriginalView()
        self._original.setMinimumSize(0, 0)
        self._preview = FormulaPreview()
        self._preview.setMinimumSize(0, 0)
        self._preview_note = QLabel()
        self._preview_note.setObjectName("secondaryText")
        self._preview_note.setWordWrap(True)
        self._preview_note.setVisible(False)
        self._preview.error_changed.connect(self._set_preview_note)
        self._preview.image_available.connect(self._image_available_changed)
        self._preview.image_ready.connect(self._receive_rendered_image)
        self._status = QLabel("Ready")
        self._status.setObjectName("statusMessage")
        self._status.setAccessibleName("MathClip status")
        self._hotkey_status = QLabel("Ctrl+Alt+M")
        self._hotkey_status.setObjectName("secondaryText")
        self._hotkey_status.setToolTip("Global capture shortcut active")
        status_bar = self.statusBar()
        status_bar.setSizeGripEnabled(False)
        status_bar.addWidget(self._status, 1)
        status_bar.addPermanentWidget(self._hotkey_status)
        self._preview_timer = QTimer(self, singleShot=True, interval=200)
        self._preview_timer.timeout.connect(self._update_preview)
        self._editor.textChanged.connect(self._edit_changed)

        header = QHBoxLayout()
        header.setSpacing(6)
        header.addWidget(self._capture)
        header.addWidget(self._retry)
        header.addWidget(self._retry_adjusted)
        header.addWidget(self._toolbar_separator())
        header.addWidget(self._model_selector)
        header.addWidget(self._manage_models)
        header.addWidget(self._toolbar_separator())
        header.addWidget(self._theme_selector)
        header.addWidget(self._about_button)
        header.addStretch()
        actions = QHBoxLayout()
        actions.addWidget(self._reset)
        actions.addStretch()
        for button in self._text_copy_buttons:
            actions.addWidget(button)
        previews = QSplitter(Qt.Orientation.Horizontal)
        previews.setChildrenCollapsible(False)
        previews.setHandleWidth(8)
        previews.addWidget(
            self._panel(
                "Original capture",
                self._original,
                zoom_target=self._original,
                side="left",
            )
        )
        previews.addWidget(
            self._panel(
                "Rendered preview",
                self._preview,
                self._copy_image,
                zoom_target=self._preview,
                side="right",
            )
        )
        previews.setStretchFactor(0, 1)
        previews.setStretchFactor(1, 1)
        previews.setSizes([450, 450])

        editor_label = QLabel("&LaTeX source")
        editor_label.setObjectName("sectionHeading")
        editor_label.setBuddy(self._editor)

        editor_panel = QWidget()
        editor_panel.setMinimumHeight(110)
        editor_layout = QVBoxLayout(editor_panel)
        editor_layout.setContentsMargins(0, 4, 0, 0)
        editor_layout.setSpacing(6)
        editor_layout.addWidget(editor_label)
        editor_layout.addWidget(self._editor, 1)

        main_split = QSplitter(Qt.Orientation.Vertical)
        main_split.setChildrenCollapsible(False)
        main_split.setHandleWidth(8)
        main_split.addWidget(previews)
        main_split.addWidget(editor_panel)
        main_split.setStretchFactor(0, 3)
        main_split.setStretchFactor(1, 2)
        main_split.setSizes([320, 180])

        body = QWidget()
        layout = QVBoxLayout(body)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)
        layout.addLayout(header)
        layout.addWidget(main_split, 1)
        layout.addWidget(self._preview_note)
        layout.addLayout(actions)
        self.setCentralWidget(body)

        self._tray = QSystemTrayIcon(icon, self)
        self._tray.setToolTip("MathClip")
        self._tray_menu = QMenu(self)
        self._tray_menu.addAction("Capture area", self.capture)
        self._tray_menu.addAction("Open review", self.open_review)
        self._tray_menu.addAction("Check for updates", self.check_for_updates)
        self._tray_menu.addAction("About MathClip", self.open_about)
        self._tray_menu.addSeparator()
        self._tray_menu.addAction("Exit", self.exit_app)
        self._tray.setContextMenu(self._tray_menu)
        self._tray.activated.connect(self._tray_activated)
        self._tray.show()
        self._update_worker: UpdateCheckWorker | None = None
        self._apply_current_theme()
        self._refresh_model_selector()
        if self._settings.selected_model_id != self._active_model_id:
            self._settings.selected_model_id = self._active_model_id
            self._settings_store.save(self._settings)
            self._set_status(
                "Saved OCR model was unavailable; switched to Pix2Text MFR 1.5."
            )
        self._sync_controls()

    @staticmethod
    def _toolbar_separator() -> QFrame:
        sep = QFrame()
        sep.setObjectName("toolbarSeparator")
        sep.setFixedSize(1, 20)
        return sep

    @staticmethod
    def _panel(
        title, widget, action=None, *, header_height=32, zoom_target=None, side=""
    ):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        left_margin = 6 if side == "right" else 0
        right_margin = 6 if side == "left" else 0
        layout.setContentsMargins(left_margin, 0, right_margin, 0)
        layout.setSpacing(6)

        header_box = QWidget(panel)
        header_box.setFixedHeight(header_height)
        header = QHBoxLayout(header_box)
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(6)
        title_label = QLabel(title, header_box)
        title_label.setObjectName("sectionHeading")
        title_label.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        header.addWidget(title_label)
        header.addStretch()
        if zoom_target is not None:
            zoom_out = QPushButton("−", header_box)
            zoom_out.setObjectName("iconButton")
            zoom_out.setFixedWidth(28)
            zoom_out.setToolTip("Zoom out")
            zoom_out.clicked.connect(zoom_target.zoom_out)
            zoom_label = QLabel("100%", header_box)
            zoom_label.setObjectName("secondaryText")
            zoom_label.setMinimumWidth(38)
            zoom_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            zoom_in = QPushButton("+", header_box)
            zoom_in.setObjectName("iconButton")
            zoom_in.setFixedWidth(28)
            zoom_in.setToolTip("Zoom in")
            zoom_in.clicked.connect(zoom_target.zoom_in)
            fit_btn = QPushButton("Fit", header_box)
            fit_btn.setToolTip("Fit to view")
            fit_btn.clicked.connect(zoom_target.reset_fit)
            zoom_target.zoom_changed.connect(
                lambda pct, lbl=zoom_label: lbl.setText(f"{pct}%")
            )
            for ctrl in (zoom_out, zoom_label, zoom_in, fit_btn):
                header.addWidget(ctrl, 0, Qt.AlignmentFlag.AlignVCenter)
        if action is not None:
            header.addWidget(action, 0, Qt.AlignmentFlag.AlignVCenter)

        viewport = QFrame(panel)
        viewport.setObjectName("comparisonViewport")
        viewport.setMinimumSize(220, 150)
        viewport_layout = QVBoxLayout(viewport)
        viewport_layout.setContentsMargins(1, 1, 1, 1)
        viewport_layout.addWidget(widget)

        layout.addWidget(header_box)
        layout.addWidget(viewport, 1)
        return panel

    def capture(self):
        if self._selecting or self._ocr.isRunning() or self._copying_preview:
            return
        self._selecting = True
        self._was_visible = self.isVisible()
        self.hide()
        # Allow the compositor to remove MathClip from the frozen desktop.
        QTimer.singleShot(180, self._open_capture)

    def _open_capture(self):
        try:
            self._selector.open()
        except Exception as error:
            self._selector.cancel()
            self._selecting = False
            self._set_status(
                "Screen capture failed",
                state="error",
                tooltip=f"Screen capture failed. {error}",
            )
            self.open_review()

    def _set_status(
        self, message: str, *, state: str = "normal", tooltip: str = ""
    ) -> None:
        self._status.setText(message)
        self._status.setToolTip(tooltip or message)
        self._status.setProperty("statusState", state)
        self._status.style().unpolish(self._status)
        self._status.style().polish(self._status)

    def set_hotkey_available(self, available: bool) -> None:
        if available:
            self._hotkey_status.setText("Ctrl+Alt+M")
            self._hotkey_status.setToolTip("Global capture shortcut active")
            self._hotkey_status.setProperty("statusState", "normal")
        else:
            self._hotkey_status.setText("Ctrl+Alt+M unavailable")
            self._hotkey_status.setToolTip("Use Capture area or the tray menu.")
            self._hotkey_status.setProperty("statusState", "error")
        self._hotkey_status.style().unpolish(self._hotkey_status)
        self._hotkey_status.style().polish(self._hotkey_status)

    def _capture_cancelled(self):
        self._selecting = False
        if self._was_visible:
            self.open_review()
        self._set_status("Capture cancelled.")

    def _handle_capture(self, image):
        self._selecting = False
        self._captured_image = image.copy()
        self._last_preprocessing = PreprocessingOptions()
        self._original.set_image(self._captured_image)
        self._preview.reset_fit()
        self._raw = ""
        self._editor.clear()
        self.open_review()
        self._start_ocr(self._captured_image.copy(), is_retry=False)

    def _start_ocr(
        self,
        image,
        *,
        is_retry: bool,
        preprocessing: PreprocessingOptions | None = None,
    ):
        self._ocr_request_id += 1
        self._set_status(
            "Retrying OCR…" if is_retry else "Recognizing…",
            state="busy",
        )
        request = OCRRequest(
            request_id=self._ocr_request_id,
            model_id=self._active_model_id,
            image=image,
            preprocessing=preprocessing or PreprocessingOptions(),
        )
        if not self._ocr.submit(request):
            self._set_status(
                "Wait for the current OCR operation to finish.", state="busy"
            )
            return
        self._sync_controls()

    def _recognized(self, result):
        if result.request_id != self._ocr_request_id:
            return
        formatted = format_latex_multiline(result.latex)
        self._raw = formatted
        self._editor.setPlainText(formatted)
        self._editor.setFocus()
        self._set_status(
            f"Recognition complete · {result.elapsed_seconds:.2f} s",
            state="success",
        )

    def _failed(self, request_id, message):
        if request_id != self._ocr_request_id:
            return
        self._set_status("Recognition failed", state="error", tooltip=message)
        self.open_review()

    def _has_manual_edits(self) -> bool:
        current = self._editor.toPlainText()
        return bool(current.strip()) and current != self._raw

    def _confirm_replace_edits(self) -> bool:
        if not self._has_manual_edits():
            return True
        answer = QMessageBox.question(
            self,
            "Replace edited LaTeX?",
            "You have manually edited the LaTeX source. "
            "Replace it with the new OCR result?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        return answer == QMessageBox.StandardButton.Yes

    def retry_ocr(self):
        if (
            self._ocr.isRunning()
            or self._copying_preview
            or self._captured_image is None
        ):
            return
        if not self._confirm_replace_edits():
            return
        self._start_ocr(self._captured_image.copy(), is_retry=True)

    def retry_with_adjustments(self):
        if (
            self._ocr.isRunning()
            or self._copying_preview
            or self._captured_image is None
        ):
            return
        dialog = _AdjustmentsDialog(
            self._captured_image, self._last_preprocessing, self
        )
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        if not self._confirm_replace_edits():
            return
        self._last_preprocessing = dialog.options()
        self._start_ocr(
            self._captured_image.copy(),
            is_retry=True,
            preprocessing=self._last_preprocessing,
        )

    def _apply_current_theme(self) -> None:
        resolved = apply_theme(self._app, self._settings.theme)
        self._preview.set_theme(resolved == "dark")

    def _theme_selected(self, index: int) -> None:
        if index < 0:
            return
        mode = self._theme_selector.itemData(index)
        if not isinstance(mode, str):
            return
        self._settings.theme = mode
        self._settings_store.save(self._settings)
        self._apply_current_theme()

    def _resolve_initial_model_id(self) -> str:
        candidate = self._settings.selected_model_id
        for entry in self._catalog:
            if entry.model_id == candidate:
                if self._model_store.status(entry) in {
                    ModelState.BUNDLED,
                    ModelState.INSTALLED,
                }:
                    return candidate
                break
        return DEFAULT_MODEL_ID

    def _refresh_model_selector(self) -> None:
        self._model_selector.blockSignals(True)
        self._model_selector.clear()
        selected_index = 0
        for idx, entry in enumerate(self._catalog):
            state = self._model_store.status(entry)
            suffix = (
                "Bundled"
                if state == ModelState.BUNDLED
                else "Installed"
                if state == ModelState.INSTALLED
                else "Not installed"
                if state == ModelState.NOT_INSTALLED
                else "Corrupted"
            )
            self._model_selector.addItem(
                f"{entry.display_name} ({suffix})", entry.model_id
            )
            self._model_selector.setItemData(
                idx,
                f"{entry.description}\nLicense: {entry.license}",
                Qt.ItemDataRole.ToolTipRole,
            )
            if entry.model_id == self._active_model_id:
                selected_index = idx
        self._model_selector.setCurrentIndex(selected_index)
        self._model_selector.blockSignals(False)

    def _model_selected(self, index: int) -> None:
        if index < 0:
            return
        model_id = self._model_selector.itemData(index)
        entry = next((e for e in self._catalog if e.model_id == model_id), None)
        if entry is None:
            return
        state = self._model_store.status(entry)
        if state not in {ModelState.BUNDLED, ModelState.INSTALLED}:
            self._refresh_model_selector()
            self._set_status(
                f"{entry.display_name} is not installed. "
                "Use Models… to install it first."
            )
            return
        self._active_model_id = model_id
        self._settings.selected_model_id = model_id
        self._settings_store.save(self._settings)
        self._set_status(f"Active OCR model: {entry.display_name}")

    def open_about(self) -> None:
        dialog = AboutDialog(self, on_check_updates=self.check_for_updates)
        dialog.exec()

    def check_for_updates(self) -> None:
        if self._update_worker is not None and self._update_worker.isRunning():
            return
        self._set_status("Checking for updates…", state="busy")
        worker = UpdateCheckWorker(self)
        worker.completed.connect(self._handle_update_result)
        worker.finished.connect(self._clear_update_worker)
        self._update_worker = worker
        worker.start()

    def _clear_update_worker(self) -> None:
        self._update_worker = None

    def _handle_update_result(self, result: UpdateCheckResult) -> None:
        status_state = "error" if result.status == UpdateStatus.FAILED else "normal"
        self._set_status(result.message, state=status_state)
        if result.status == UpdateStatus.UP_TO_DATE:
            QMessageBox.information(self, "Up to date", result.message)
            return
        if result.status == UpdateStatus.UPDATE_AVAILABLE:
            box = QMessageBox(self)
            box.setIcon(QMessageBox.Icon.Information)
            box.setWindowTitle("Update available")
            box.setText(result.message)
            open_btn = box.addButton("Open Releases", QMessageBox.ButtonRole.AcceptRole)
            box.addButton("Close", QMessageBox.ButtonRole.RejectRole)
            box.exec()
            if box.clickedButton() == open_btn:
                QDesktopServices.openUrl(QUrl(result.release_url))
            return
        QMessageBox.warning(self, "Update check failed", result.message)

    def open_model_manager(self) -> None:
        if self._ocr.isRunning():
            return
        dialog = ModelManagerDialog(self._catalog, self._model_store, self)
        dialog.models_changed.connect(self._on_models_changed)
        dialog.exec()

    def _on_models_changed(self) -> None:
        active_entry = next(
            (e for e in self._catalog if e.model_id == self._active_model_id), None
        )
        if active_entry is None or self._model_store.status(active_entry) not in {
            ModelState.BUNDLED,
            ModelState.INSTALLED,
        }:
            if not self._ocr.isRunning():
                self._engine_manager.close()
            self._active_model_id = DEFAULT_MODEL_ID
            self._settings.selected_model_id = DEFAULT_MODEL_ID
            self._settings_store.save(self._settings)
            self._set_status(
                "Active model was removed; switched back to Pix2Text MFR 1.5."
            )
        self._refresh_model_selector()

    def _sync_controls(self):
        busy = self._ocr.isRunning()
        available = not busy and not self._copying_preview
        self._capture.setEnabled(available)
        self._retry.setEnabled(available and self._captured_image is not None)
        self._retry_adjusted.setEnabled(available and self._captured_image is not None)
        self._model_selector.setEnabled(available)
        self._manage_models.setEnabled(available)
        self._editor.setReadOnly(busy)
        self._reset.setEnabled(not busy and bool(self._raw))
        has_source = bool(self._editor.toPlainText().strip())
        for button in self._text_copy_buttons:
            button.setEnabled(available and has_source)
        self._copy_image.setEnabled(available and self._preview_available)

    def _set_preview_note(self, text: str) -> None:
        self._preview_note.setText(text)
        self._preview_note.setVisible(bool(text))

    def _image_available_changed(self, available):
        self._preview_available = available
        self._sync_controls()

    def _edit_changed(self):
        self._preview_available = False
        self._preview_timer.start()
        self._sync_controls()

    def _update_preview(self):
        self._preview.show_formula(self._editor.toPlainText().strip())

    def _copy_latex(self):
        self._copy_text(self._editor.toPlainText().strip(), "LaTeX")

    def _copy_markdown(self, *, block):
        latex = self._editor.toPlainText().strip()
        if latex:
            name = "Markdown block" if block else "Markdown inline"
            self._copy_text(to_markdown(latex, block=block), name)

    def _copy_unicode(self):
        latex = self._editor.toPlainText().strip()
        if not latex or self._ocr.isRunning() or self._copying_preview:
            return
        output = to_unicode(latex)
        warning = "\n".join(output.warnings)
        if output.fidelity is UnicodeFidelity.UNSUPPORTED:
            QMessageBox.warning(self, "Unicode copy unavailable", warning)
            return
        if output.fidelity is UnicodeFidelity.APPROXIMATE:
            message = QMessageBox(self)
            message.setIcon(QMessageBox.Icon.Warning)
            message.setWindowTitle("Confirm Unicode copy")
            message.setTextFormat(Qt.TextFormat.PlainText)
            message.setText(
                "This Unicode conversion changes the formula's layout or styling."
            )
            message.setInformativeText(warning)
            message.setDetailedText(output.text)
            copy = message.addButton("Copy Unicode", QMessageBox.ButtonRole.AcceptRole)
            cancel = message.addButton(QMessageBox.StandardButton.Cancel)
            message.setDefaultButton(cancel)
            message.exec()
            if (
                message.clickedButton() != copy
                or latex != self._editor.toPlainText().strip()
            ):
                return
        self._copy_text(output.text, "Unicode")

    def _copy_text(self, text, label):
        if not text or self._ocr.isRunning() or self._copying_preview:
            return
        clipboard = self._app.clipboard()
        self._write_clipboard(
            lambda: clipboard.setText(text),
            lambda: clipboard.text() == text,
            f"{label} copied.",
        )

    def _write_clipboard(self, write, verify, success):
        self._clipboard_request += 1
        request = self._clipboard_request

        def attempt(remaining):
            write()
            if verify():
                self._set_status(success, state="success")
                return
            if remaining == 0:
                self._set_status(
                    "Windows could not write to the clipboard. Try again.",
                    state="error",
                )
                return
            sequence = _USER32.GetClipboardSequenceNumber()

            def retry():
                if request != self._clipboard_request:
                    return
                if verify():
                    self._set_status(success, state="success")
                elif sequence == _USER32.GetClipboardSequenceNumber():
                    attempt(remaining - 1)
                else:
                    self._set_status(
                        "The clipboard changed before copying completed.",
                        state="error",
                    )

            QTimer.singleShot(65, self, retry)

        attempt(3)

    def _copy_rendered_image(self):
        if not self._preview_available or self._copying_preview:
            return
        self._copying_preview = True
        self._set_status("Preparing the formula image…", state="busy")
        self._sync_controls()
        self._preview.export_image()

    def _receive_rendered_image(self, image, error):
        self._copying_preview = False
        self._sync_controls()
        if error:
            self._set_status(error, state="error")
            return
        clipboard = self._app.clipboard()
        self._write_clipboard(
            lambda: clipboard.setImage(image),
            lambda: clipboard.image().size() == image.size(),
            "Rendered image copied.",
        )

    def _tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.open_review()

    def open_review(self):
        if not self._selecting:
            self.showNormal()
            self.raise_()
            self.activateWindow()

    def exit_app(self):
        if self._ocr.isRunning():
            self.open_review()
            self._set_status(
                "Wait for the current OCR operation before exiting.", state="busy"
            )
            return
        if self._update_worker is not None and self._update_worker.isRunning():
            self._update_worker.wait(200)
            if self._update_worker.isRunning():
                self.open_review()
                self._set_status(
                    "Wait for the update check to finish before exiting.",
                    state="busy",
                )
                return
        self._ocr.shutdown()
        self._app.quit()

    def closeEvent(self, event):
        if self._tray.isVisible():
            event.ignore()
            self.hide()
            return
        if self._ocr.isRunning() or (
            self._update_worker is not None and self._update_worker.isRunning()
        ):
            event.ignore()
            self.exit_app()
            return
        self._ocr.shutdown()
        super().closeEvent(event)
        self._app.quit()


def main():
    # Identify MathClip to the Windows shell before creating a window.
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
        wintypes.LPCWSTR("KnightChaser.MathClip")
    )
    enable_per_monitor_dpi()
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    app.setQuitOnLastWindowClosed(False)
    window = ReviewWindow(app)
    hotkey = CaptureHotkey(window.capture)
    app.installNativeEventFilter(hotkey)
    modifiers = 0x0001 | 0x0002 | 0x4000  # Alt, Control, and no auto-repeat.
    handle = wintypes.HWND(int(window.winId()))
    registered = _USER32.RegisterHotKey(handle, _HOTKEY, modifiers, ord("M"))
    window.set_hotkey_available(bool(registered))
    window.open_review()
    try:
        return app.exec()
    finally:
        if registered:
            _USER32.UnregisterHotKey(handle, _HOTKEY)
        app.removeNativeEventFilter(hotkey)
