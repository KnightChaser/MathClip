"""Light, Dark, and System appearance themes for MathClip."""

import sys

THEME_MODES = ("system", "light", "dark")

_LIGHT_QSS = """
QMainWindow, QDialog, QWidget {
    background-color: #f8fafc;
    color: #0f172a;
}
QLabel {
    background-color: transparent;
}
QLabel#sectionHeading {
    font-size: 11pt;
    font-weight: 600;
    color: #0f172a;
}
QLabel#secondaryText {
    font-size: 9pt;
    color: #475569;
}
QStatusBar {
    background-color: #f1f5f9;
    border-top: 1px solid #cbd5e1;
}
QLabel[statusState="busy"] {
    color: #0369a1;
}
QLabel[statusState="success"] {
    color: #15803d;
}
QLabel[statusState="error"] {
    color: #b91c1c;
    font-weight: 600;
}
QWidget#originalView {
    background-color: #f1f5f9;
    color: #334155;
    border: none;
    border-radius: 5px;
}
QFrame#comparisonViewport {
    background-color: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
}
QPlainTextEdit, QTextBrowser, QComboBox {
    background-color: #ffffff;
    color: #0f172a;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 4px 8px;
}
QPlainTextEdit:focus, QComboBox:focus {
    border-color: #2563eb;
}
QPlainTextEdit#latexEditor {
    padding: 8px 10px;
    selection-background-color: #0284c7;
    selection-color: #ffffff;
}
QPlainTextEdit#latexEditor:focus {
    border: 1.5px solid #0284c7;
}
QPushButton {
    background-color: #ffffff;
    color: #0f172a;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 5px 12px;
}
QPushButton:hover {
    background-color: #f1f5f9;
    border-color: #94a3b8;
}
QPushButton:disabled {
    background-color: #f1f5f9;
    color: #94a3b8;
}
QPushButton#primaryButton {
    background-color: #0284c7;
    color: #ffffff;
    border: 1px solid #0369a1;
    font-weight: 600;
}
QPushButton#primaryButton:hover {
    background-color: #0369a1;
}
QPushButton#primaryButton:disabled {
    background-color: #cbd5e1;
    color: #64748b;
    border-color: #cbd5e1;
}
QPushButton#iconButton {
    padding: 2px 0px;
    font-weight: 600;
}
QFrame#toolbarSeparator {
    background-color: #cbd5e1;
    max-width: 1px;
}
QFrame#sectionSeparator {
    background-color: #cbd5e1;
    max-height: 1px;
}
QTabWidget::pane {
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    background-color: #ffffff;
}
QTabBar::tab {
    background-color: #f1f5f9;
    color: #475569;
    border: 1px solid #cbd5e1;
    border-bottom: none;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    padding: 5px 12px;
    margin-right: 2px;
}
QTabBar::tab:selected {
    background-color: #ffffff;
    color: #0f172a;
    font-weight: 600;
}
QFrame#modelCard {
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    background-color: #ffffff;
}
QLabel#statusBadge {
    background-color: #e2e8f0;
    color: #334155;
    border-radius: 9px;
    padding: 2px 8px;
    font-size: 9pt;
    font-weight: 600;
}
QSplitter::handle {
    background-color: #e2e8f0;
    width: 4px;
    height: 4px;
}
QToolTip {
    background-color: #ffffff;
    color: #0f172a;
    border: 1px solid #cbd5e1;
    padding: 4px 6px;
}
QScrollBar:vertical, QScrollBar:horizontal {
    background-color: #f1f5f9;
    width: 10px;
    height: 10px;
    margin: 0;
}
QScrollBar::handle:vertical, QScrollBar::handle:horizontal {
    background-color: #cbd5e1;
    border-radius: 5px;
    min-height: 24px;
    min-width: 24px;
}
QScrollBar::add-line, QScrollBar::sub-line {
    width: 0;
    height: 0;
}
QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border: 1px solid #94a3b8;
    border-radius: 4px;
    background-color: #ffffff;
}
QCheckBox::indicator:checked {
    background-color: #0284c7;
    border-color: #0284c7;
}
QSlider::groove:horizontal {
    height: 4px;
    background-color: #cbd5e1;
    border-radius: 2px;
}
QSlider::handle:horizontal {
    width: 14px;
    height: 14px;
    margin: -5px 0;
    border-radius: 7px;
    background-color: #0284c7;
}
QProgressBar {
    border: 1px solid #cbd5e1;
    border-radius: 4px;
    background-color: #f1f5f9;
    text-align: center;
}
QProgressBar::chunk {
    background-color: #0284c7;
    border-radius: 3px;
}
QMenu {
    background-color: #ffffff;
    color: #0f172a;
    border: 1px solid #cbd5e1;
}
QMenu::item:selected {
    background-color: #e0f2fe;
    color: #0f172a;
}
"""

_DARK_QSS = """
QMainWindow, QDialog, QWidget {
    background-color: #111827;
    color: #e5e7eb;
}
QLabel {
    background-color: transparent;
}
QLabel#sectionHeading {
    font-size: 11pt;
    font-weight: 600;
    color: #f8fafc;
}
QLabel#secondaryText {
    font-size: 9pt;
    color: #94a3b8;
}
QStatusBar {
    background-color: #0f172a;
    border-top: 1px solid #374151;
}
QLabel[statusState="busy"] {
    color: #38bdf8;
}
QLabel[statusState="success"] {
    color: #4ade80;
}
QLabel[statusState="error"] {
    color: #f87171;
    font-weight: 600;
}
QWidget#originalView {
    background-color: #1f2937;
    color: #cbd5e1;
    border: none;
    border-radius: 5px;
}
QFrame#comparisonViewport {
    background-color: #1f2937;
    border: 1px solid #374151;
    border-radius: 6px;
}
QPlainTextEdit, QTextBrowser, QComboBox {
    background-color: #1f2937;
    color: #f3f4f6;
    border: 1px solid #374151;
    border-radius: 6px;
    padding: 4px 8px;
}
QPlainTextEdit:focus, QComboBox:focus {
    border-color: #60a5fa;
}
QPlainTextEdit#latexEditor {
    padding: 8px 10px;
    selection-background-color: #0ea5e9;
    selection-color: #0f172a;
}
QPlainTextEdit#latexEditor:focus {
    border: 1.5px solid #38bdf8;
}
QComboBox QAbstractItemView {
    background-color: #1f2937;
    color: #f3f4f6;
    selection-background-color: #2563eb;
}
QPushButton {
    background-color: #1f2937;
    color: #f3f4f6;
    border: 1px solid #374151;
    border-radius: 6px;
    padding: 5px 12px;
}
QPushButton:hover {
    background-color: #374151;
    border-color: #4b5563;
}
QPushButton:disabled {
    background-color: #111827;
    color: #6b7280;
    border-color: #1f2937;
}
QPushButton#primaryButton {
    background-color: #0ea5e9;
    color: #0f172a;
    border: 1px solid #38bdf8;
    font-weight: 600;
}
QPushButton#primaryButton:hover {
    background-color: #38bdf8;
}
QPushButton#primaryButton:disabled {
    background-color: #1e293b;
    color: #64748b;
    border-color: #1e293b;
}
QPushButton#iconButton {
    padding: 2px 0px;
    font-weight: 600;
}
QFrame#toolbarSeparator {
    background-color: #374151;
    max-width: 1px;
}
QFrame#sectionSeparator {
    background-color: #374151;
    max-height: 1px;
}
QTabWidget::pane {
    border: 1px solid #374151;
    border-radius: 6px;
    background-color: #1f2937;
}
QTabBar::tab {
    background-color: #111827;
    color: #94a3b8;
    border: 1px solid #374151;
    border-bottom: none;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    padding: 5px 12px;
    margin-right: 2px;
}
QTabBar::tab:selected {
    background-color: #1f2937;
    color: #f8fafc;
    font-weight: 600;
}
QFrame#modelCard {
    border: 1px solid #374151;
    border-radius: 6px;
    background-color: #1f2937;
}
QLabel#statusBadge {
    background-color: #334155;
    color: #e2e8f0;
    border-radius: 9px;
    padding: 2px 8px;
    font-size: 9pt;
    font-weight: 600;
}
QSplitter::handle {
    background-color: #374151;
    width: 4px;
    height: 4px;
}
QToolTip {
    background-color: #1f2937;
    color: #f8fafc;
    border: 1px solid #475569;
    padding: 4px 6px;
}
QScrollBar:vertical, QScrollBar:horizontal {
    background-color: #0f172a;
    width: 10px;
    height: 10px;
    margin: 0;
}
QScrollBar::handle:vertical, QScrollBar::handle:horizontal {
    background-color: #334155;
    border-radius: 5px;
    min-height: 24px;
    min-width: 24px;
}
QScrollBar::add-line, QScrollBar::sub-line {
    width: 0;
    height: 0;
}
QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border: 1px solid #475569;
    border-radius: 4px;
    background-color: #1f2937;
}
QCheckBox::indicator:checked {
    background-color: #0ea5e9;
    border-color: #0ea5e9;
}
QSlider::groove:horizontal {
    height: 4px;
    background-color: #334155;
    border-radius: 2px;
}
QSlider::handle:horizontal {
    width: 14px;
    height: 14px;
    margin: -5px 0;
    border-radius: 7px;
    background-color: #0ea5e9;
}
QProgressBar {
    border: 1px solid #374151;
    border-radius: 4px;
    background-color: #111827;
    text-align: center;
}
QProgressBar::chunk {
    background-color: #0ea5e9;
    border-radius: 3px;
}
QMenu {
    background-color: #1f2937;
    color: #f3f4f6;
    border: 1px solid #374151;
}
QMenu::item:selected {
    background-color: #0284c7;
    color: #ffffff;
}
"""


def detect_system_dark() -> bool:
    """Return True when Windows AppsUseLightTheme is 0; False otherwise."""
    if sys.platform != "win32":
        return False
    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
        ) as key:
            value, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
            return int(value) == 0
    except OSError:
        return False


def resolve_theme(mode: str, *, system_dark: bool | None = None) -> str:
    """Resolve 'system', 'light', or 'dark' to 'light' or 'dark'."""
    normalized = (mode or "system").lower()
    if normalized == "dark":
        return "dark"
    if normalized == "light":
        return "light"
    is_dark = detect_system_dark() if system_dark is None else system_dark
    return "dark" if is_dark else "light"


def build_stylesheet(resolved_theme: str) -> str:
    """Return the Qt stylesheet for 'light' or 'dark'."""
    return _DARK_QSS if resolved_theme == "dark" else _LIGHT_QSS


def apply_theme(app, mode: str) -> str:
    """Apply the resolved theme to QApplication and return 'light' or 'dark'."""
    resolved = resolve_theme(mode)
    app.setStyleSheet(build_stylesheet(resolved))
    return resolved
