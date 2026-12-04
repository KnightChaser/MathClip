"""Frozen desktop capture with selection in native Windows pixel coordinates."""

import ctypes
from ctypes import wintypes

from PIL import ImageGrab
from PIL.ImageQt import ImageQt
from PySide6.QtCore import QObject, QPoint, QRect, Qt, Signal
from PySide6.QtGui import QColor, QGuiApplication, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QWidget

_USER32 = ctypes.windll.user32
_MONITOR_CALLBACK = ctypes.WINFUNCTYPE(
    wintypes.BOOL,
    wintypes.HMONITOR,
    wintypes.HDC,
    ctypes.POINTER(wintypes.RECT),
    wintypes.LPARAM,
)


class _MonitorInfo(ctypes.Structure):
    _fields_ = [
        ("size", wintypes.DWORD),
        ("monitor", wintypes.RECT),
        ("work", wintypes.RECT),
        ("flags", wintypes.DWORD),
        ("device", wintypes.WCHAR * 32),
    ]


_USER32.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.POINTER(_MonitorInfo)]
_USER32.GetMonitorInfoW.restype = wintypes.BOOL


def enable_per_monitor_dpi():
    """The packaged EXE sets this in its manifest; source runs need it too."""
    _USER32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))


def monitor_rectangles():
    result = {}

    @_MONITOR_CALLBACK
    def read_monitor(handle, _dc, _rect, _data):
        info = _MonitorInfo()
        info.size = ctypes.sizeof(info)
        if _USER32.GetMonitorInfoW(handle, ctypes.byref(info)):
            bounds = info.monitor
            result[info.device.casefold()] = QRect(
                bounds.left,
                bounds.top,
                bounds.right - bounds.left,
                bounds.bottom - bounds.top,
            )
        return True

    if not _USER32.EnumDisplayMonitors(None, None, read_monitor, 0):
        raise ctypes.WinError()
    return result


def cursor_pixel():
    point = wintypes.POINT()
    if not _USER32.GetCursorPos(ctypes.byref(point)):
        raise ctypes.WinError()
    return QPoint(point.x, point.y)


class DesktopSelection(QObject):
    selected = Signal(object)
    cancelled = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._overlays = []
        self._start = None
        self._current = None
        self._desktop = None
        self._origin = QPoint()
        self._app = QGuiApplication.instance()
        self._app.screenAdded.connect(self.cancel)
        self._app.screenRemoved.connect(self.cancel)

    @property
    def region(self):
        if self._start is None or self._current is None:
            return QRect()
        return QRect(
            min(self._start.x(), self._current.x()),
            min(self._start.y(), self._current.y()),
            abs(self._start.x() - self._current.x()),
            abs(self._start.y() - self._current.y()),
        )

    def open(self):
        native = monitor_rectangles()
        screens = self._app.screens()
        if not screens or any(s.name().casefold() not in native for s in screens):
            raise RuntimeError("Windows and Qt reported different monitor layouts.")
        self._origin = QPoint(
            _USER32.GetSystemMetrics(76), _USER32.GetSystemMetrics(77)
        )
        self._desktop = ImageGrab.grab(all_screens=True)
        dimensions = _USER32.GetSystemMetrics(78), _USER32.GetSystemMetrics(79)
        if self._desktop.size != dimensions:
            self._desktop = None
            raise RuntimeError("The display configuration changed during capture.")
        for screen in screens:
            rect = native[screen.name().casefold()]
            tile = self._crop(rect)
            overlay = _Overlay(self, screen, rect, QPixmap.fromImage(ImageQt(tile)))
            self._overlays.append(overlay)
            overlay.showFullScreen()
        focused = next(
            (
                window
                for window in self._overlays
                if window.native.contains(cursor_pixel())
            ),
            self._overlays[0],
        )
        focused.raise_()
        focused.activateWindow()

    def _crop(self, rect):
        x = rect.x() - self._origin.x()
        y = rect.y() - self._origin.y()
        return self._desktop.crop((x, y, x + rect.width(), y + rect.height()))

    def begin(self):
        self._start = cursor_pixel()
        self.update()

    def update(self):
        if self._start is not None:
            self._current = cursor_pixel()
            for overlay in self._overlays:
                overlay.update()

    def finish(self):
        if self._start is None:
            return
        self.update()
        region = self.region
        if region.width() < 8 or region.height() < 8:
            self.cancel()
            return
        image = self._crop(region)
        self._close()
        self.selected.emit(image)

    def cancel(self, _screen=None):
        if self._overlays:
            self._close()
            self.cancelled.emit()

    def _close(self):
        for overlay in self._overlays:
            overlay.close()
            overlay.deleteLater()
        self._overlays.clear()
        self._desktop = self._start = self._current = None


class _Overlay(QWidget):
    def __init__(self, selection, screen, native, snapshot):
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool,
        )
        self.selection = selection
        self.native = native
        self.snapshot = snapshot
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent)
        self.winId()
        self.windowHandle().setScreen(screen)
        self.setGeometry(screen.geometry())

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.drawPixmap(self.rect(), self.snapshot)
        painter.fillRect(self.rect(), QColor(0, 0, 0, 115))
        region = self.selection.region
        visible = region.intersected(self.native)
        if visible.isEmpty():
            painter.setPen(Qt.GlobalColor.white)
            painter.drawText(18, 30, "Drag around a formula  ·  Esc to cancel")
            return
        x = (visible.x() - self.native.x()) * self.width() / self.native.width()
        y = (visible.y() - self.native.y()) * self.height() / self.native.height()
        width = visible.width() * self.width() / self.native.width()
        height = visible.height() * self.height() / self.native.height()
        target = QRect(round(x), round(y), round(width), round(height))
        source = visible.translated(-self.native.topLeft())
        painter.drawPixmap(target, self.snapshot, source)
        painter.setPen(QPen(QColor("#60a5fa"), 2))
        painter.drawRect(target.adjusted(0, 0, -1, -1))
        painter.setPen(Qt.GlobalColor.white)
        painter.drawText(
            target.left() + 5,
            max(18, target.top() - 6),
            f"{region.width()} × {region.height()} px",
        )

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.selection.begin()
        elif event.button() == Qt.MouseButton.RightButton:
            self.selection.cancel()

    def mouseMoveEvent(self, event):
        self.selection.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.selection.finish()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.selection.cancel()
