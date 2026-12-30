"""Zoomable and pannable image viewport for captured and preprocessed formulas."""

from PIL.ImageQt import ImageQt
from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QPainter, QPixmap
from PySide6.QtWidgets import QWidget


class OriginalImageView(QWidget):
    """Displays a PIL image with fit-to-view, wheel zoom, and drag panning."""

    zoom_changed = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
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

    def _is_pannable(self) -> bool:
        if self._original.isNull():
            return False
        scale = self._current_scale()
        return (
            self._original.width() * scale > self.width() + 1
            or self._original.height() * scale > self.height() + 1
        )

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
        if self._is_pannable():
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
        if event.button() == Qt.MouseButton.LeftButton and self._is_pannable():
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
