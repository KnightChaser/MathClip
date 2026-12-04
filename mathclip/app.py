"""MathClip review window, tray commands, and capture-to-copy coordination."""

import ctypes
import sys
from ctypes import wintypes
from pathlib import Path

from PIL.ImageQt import ImageQt
from PySide6.QtCore import QAbstractNativeEventFilter, Qt, QThread, QTimer, Signal
from PySide6.QtGui import QFontDatabase, QFontInfo, QIcon, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from .capture import DesktopSelection, enable_per_monitor_dpi
from .ocr import Pix2TextEngine
from .outputs import UnicodeFidelity, to_markdown, to_unicode
from .preview import FormulaPreview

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


class _OCRThread(QThread):
    recognized = Signal(str)
    failed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.image = None
        self._engine = None

    def run(self):
        try:
            if self._engine is None:
                self._engine = Pix2TextEngine()
            self.recognized.emit(self._engine.recognize(self.image))
        except Exception as error:
            self.failed.emit(f"OCR failed. {error}")
        finally:
            self.image = None


class _OriginalView(QLabel):
    def __init__(self):
        super().__init__("The selected image will appear here.")
        self.setAccessibleName("Original formula image")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMinimumSize(220, 150)
        self.setStyleSheet("background:#f4f6fa;color:#344054;border:1px solid #d9e0eb")
        self._original = QPixmap()

    def set_image(self, image):
        self._original = QPixmap.fromImage(ImageQt(image))
        self._scale()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._scale()

    def _scale(self):
        if not self._original.isNull():
            self.setPixmap(
                self._original.scaled(
                    self.size(),
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )


class ReviewWindow(QMainWindow):
    def __init__(self, app):
        super().__init__()
        self._app = app
        self._selecting = False
        self._was_visible = False
        self._raw = ""
        self._preview_available = False
        self._copying_preview = False
        self._clipboard_request = 0
        self.setWindowTitle("MathClip")
        self.resize(900, 620)
        self.setMinimumSize(650, 480)
        self._selector = DesktopSelection(self)
        self._selector.selected.connect(self._start_ocr)
        self._selector.cancelled.connect(self._capture_cancelled)
        self._ocr = _OCRThread(self)
        self._ocr.recognized.connect(self._recognized)
        self._ocr.failed.connect(self._failed)
        self._ocr.finished.connect(self._sync_controls)

        icon = QIcon(str(Path(__file__).with_name("assets") / "mathclip.ico"))
        app.setWindowIcon(icon)
        self.setWindowIcon(icon)
        self._capture = QPushButton("Capture area")
        self._capture.clicked.connect(self.capture)
        self._reset = QPushButton("Reset to OCR")
        self._reset.clicked.connect(lambda: self._editor.setPlainText(self._raw))
        self._copy = QPushButton("Copy LaTeX")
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
        self._editor.setAccessibleName("LaTeX source")
        self._editor.setPlaceholderText(
            "Capture a formula to transcribe it, or type LaTeX."
        )
        font = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        size = QFontInfo(font).pixelSize()
        font.setFamily("Consolas")
        font.setPixelSize(size + 2)
        self._editor.setFont(font)
        self._original = _OriginalView()
        self._preview = FormulaPreview()
        self._preview_note = QLabel()
        self._preview_note.setWordWrap(True)
        self._preview.error_changed.connect(self._preview_note.setText)
        self._preview.image_available.connect(self._image_available_changed)
        self._preview.image_ready.connect(self._receive_rendered_image)
        self._status = QLabel("Choose Capture area to select a formula.")
        self._status.setAccessibleName("MathClip status")
        self._status.setWordWrap(True)
        self._preview_timer = QTimer(self, singleShot=True, interval=200)
        self._preview_timer.timeout.connect(self._update_preview)
        self._editor.textChanged.connect(self._edit_changed)

        header = QHBoxLayout()
        header.addWidget(self._capture)
        header.addStretch()
        header.addWidget(QLabel("Ctrl+Alt+M"))
        actions = QHBoxLayout()
        actions.addWidget(self._reset)
        actions.addStretch()
        for button in self._text_copy_buttons:
            actions.addWidget(button)
        previews = QSplitter()
        previews.addWidget(self._panel("Original capture", self._original))
        previews.addWidget(
            self._panel("Rendered preview", self._preview, self._copy_image)
        )
        previews.setSizes([450, 450])

        body = QWidget()
        layout = QVBoxLayout(body)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(10)
        layout.addLayout(header)
        layout.addWidget(previews, 3)
        layout.addWidget(self._preview_note)
        editor_label = QLabel("&LaTeX source")
        editor_label.setBuddy(self._editor)
        layout.addWidget(editor_label)
        layout.addWidget(self._editor, 2)
        layout.addLayout(actions)
        layout.addWidget(self._status)
        self.setCentralWidget(body)

        self._tray = QSystemTrayIcon(icon, self)
        self._tray.setToolTip("MathClip")
        self._tray_menu = QMenu(self)
        self._tray_menu.addAction("Capture area", self.capture)
        self._tray_menu.addAction("Open review", self.open_review)
        self._tray_menu.addSeparator()
        self._tray_menu.addAction("Exit", self.exit_app)
        self._tray.setContextMenu(self._tray_menu)
        self._tray.activated.connect(self._tray_activated)
        self._tray.show()
        self._sync_controls()

    @staticmethod
    def _panel(title, widget, action=None):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        header = QHBoxLayout()
        header.addWidget(QLabel(title))
        header.addStretch()
        if action is not None:
            header.addWidget(action)
        layout.addLayout(header)
        layout.addWidget(widget, 1)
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
            self._failed(f"Screen capture failed. {error}")

    def _capture_cancelled(self):
        self._selecting = False
        if self._was_visible:
            self.open_review()
        self._status.setText("Capture cancelled.")

    def _start_ocr(self, image):
        self._selecting = False
        self._original.set_image(image)
        self._raw = ""
        self._editor.clear()
        self._status.setText("Reading the capture locally…")
        self.open_review()
        self._ocr.image = image
        self._ocr.start()
        self._sync_controls()

    def _recognized(self, latex):
        self._raw = latex
        self._editor.setPlainText(latex)
        self._editor.setFocus()
        self._status.setText("Review the transcription, then choose a copy format.")

    def _failed(self, message):
        self._status.setText(message)
        self.open_review()

    def _sync_controls(self):
        busy = self._ocr.isRunning()
        available = not busy and not self._copying_preview
        self._capture.setEnabled(available)
        self._editor.setReadOnly(busy)
        self._reset.setEnabled(not busy and bool(self._raw))
        has_source = bool(self._editor.toPlainText().strip())
        for button in self._text_copy_buttons:
            button.setEnabled(available and has_source)
        self._copy_image.setEnabled(available and self._preview_available)

    def _image_available_changed(self, available):
        self._preview_available = available
        self._sync_controls()

    def _edit_changed(self):
        self._preview.show_formula("")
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
                self._status.setText(success)
                return
            if remaining == 0:
                self._status.setText(
                    "Windows could not write to the clipboard. Try again."
                )
                return
            sequence = _USER32.GetClipboardSequenceNumber()

            def retry():
                if request != self._clipboard_request:
                    return
                if verify():
                    self._status.setText(success)
                elif sequence == _USER32.GetClipboardSequenceNumber():
                    attempt(remaining - 1)
                else:
                    self._status.setText(
                        "The clipboard changed before copying completed."
                    )

            QTimer.singleShot(65, self, retry)

        attempt(3)

    def _copy_rendered_image(self):
        if not self._preview_available or self._copying_preview:
            return
        self._copying_preview = True
        self._status.setText("Preparing the formula image…")
        self._sync_controls()
        self._preview.export_image()

    def _receive_rendered_image(self, image, error):
        self._copying_preview = False
        self._sync_controls()
        if error:
            self._status.setText(error)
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
            self._status.setText("Wait for the current OCR operation before exiting.")
            return
        self._app.quit()

    def closeEvent(self, event):
        if self._tray.isVisible():
            event.ignore()
            self.hide()
        else:
            super().closeEvent(event)


def main():
    # Identify MathClip to the Windows shell before creating a window.
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
        wintypes.LPCWSTR("KnightChaser.MathClip")
    )
    enable_per_monitor_dpi()
    app = QApplication(sys.argv)
    app.setApplicationName("MathClip")
    app.setQuitOnLastWindowClosed(False)
    window = ReviewWindow(app)
    hotkey = CaptureHotkey(window.capture)
    app.installNativeEventFilter(hotkey)
    modifiers = 0x0001 | 0x0002 | 0x4000  # Alt, Control, and no auto-repeat.
    handle = wintypes.HWND(int(window.winId()))
    registered = _USER32.RegisterHotKey(handle, _HOTKEY, modifiers, ord("M"))
    if not registered:
        window.statusBar().showMessage(
            "Ctrl+Alt+M is unavailable. Use Capture area or the tray menu."
        )
    window.open_review()
    try:
        return app.exec()
    finally:
        if registered:
            _USER32.UnregisterHotKey(handle, _HOTKEY)
        app.removeNativeEventFilter(hotkey)
