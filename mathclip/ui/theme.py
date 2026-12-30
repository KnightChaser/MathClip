"""Light, Dark, and System appearance themes for MathClip."""

import sys
from string import Template

THEME_MODES = ("system", "light", "dark")

_LIGHT_PALETTE: dict[str, str] = {
    "window_bg": "#f8fafc",
    "window_fg": "#0f172a",
    "heading_fg": "#0f172a",
    "secondary_fg": "#475569",
    "status_bg": "#f1f5f9",
    "border": "#cbd5e1",
    "status_busy": "#0369a1",
    "status_success": "#15803d",
    "status_error": "#b91c1c",
    "original_bg": "#f1f5f9",
    "original_fg": "#334155",
    "surface_bg": "#ffffff",
    "input_fg": "#0f172a",
    "focus_border": "#2563eb",
    "editor_sel_bg": "#0284c7",
    "editor_sel_fg": "#ffffff",
    "editor_focus": "#0284c7",
    "popup_sel_bg": "#e0f2fe",
    "popup_sel_fg": "#0f172a",
    "btn_hover_bg": "#f1f5f9",
    "btn_hover_border": "#94a3b8",
    "btn_disabled_bg": "#f1f5f9",
    "btn_disabled_fg": "#94a3b8",
    "btn_disabled_border": "#cbd5e1",
    "primary_bg": "#0284c7",
    "primary_fg": "#ffffff",
    "primary_border": "#0369a1",
    "primary_hover_bg": "#0369a1",
    "primary_disabled_bg": "#cbd5e1",
    "primary_disabled_fg": "#64748b",
    "tab_bg": "#f1f5f9",
    "tab_fg": "#475569",
    "badge_bg": "#e2e8f0",
    "badge_fg": "#334155",
    "splitter_bg": "#e2e8f0",
    "tooltip_border": "#cbd5e1",
    "scroll_bg": "#f1f5f9",
    "scroll_handle": "#cbd5e1",
    "check_border": "#94a3b8",
    "accent": "#0284c7",
    "groove_bg": "#cbd5e1",
    "progress_bg": "#f1f5f9",
    "menu_sel_bg": "#e0f2fe",
    "menu_sel_fg": "#0f172a",
}

_DARK_PALETTE: dict[str, str] = {
    "window_bg": "#111827",
    "window_fg": "#e5e7eb",
    "heading_fg": "#f8fafc",
    "secondary_fg": "#94a3b8",
    "status_bg": "#0f172a",
    "border": "#374151",
    "status_busy": "#38bdf8",
    "status_success": "#4ade80",
    "status_error": "#f87171",
    "original_bg": "#1f2937",
    "original_fg": "#cbd5e1",
    "surface_bg": "#1f2937",
    "input_fg": "#f3f4f6",
    "focus_border": "#60a5fa",
    "editor_sel_bg": "#0ea5e9",
    "editor_sel_fg": "#0f172a",
    "editor_focus": "#38bdf8",
    "popup_sel_bg": "#2563eb",
    "popup_sel_fg": "#ffffff",
    "btn_hover_bg": "#374151",
    "btn_hover_border": "#4b5563",
    "btn_disabled_bg": "#111827",
    "btn_disabled_fg": "#6b7280",
    "btn_disabled_border": "#1f2937",
    "primary_bg": "#0ea5e9",
    "primary_fg": "#0f172a",
    "primary_border": "#38bdf8",
    "primary_hover_bg": "#38bdf8",
    "primary_disabled_bg": "#1e293b",
    "primary_disabled_fg": "#64748b",
    "tab_bg": "#111827",
    "tab_fg": "#94a3b8",
    "badge_bg": "#334155",
    "badge_fg": "#e2e8f0",
    "splitter_bg": "#374151",
    "tooltip_border": "#475569",
    "scroll_bg": "#0f172a",
    "scroll_handle": "#334155",
    "check_border": "#475569",
    "accent": "#0ea5e9",
    "groove_bg": "#334155",
    "progress_bg": "#111827",
    "menu_sel_bg": "#0284c7",
    "menu_sel_fg": "#ffffff",
}

_QSS_TEMPLATE = Template("""
QMainWindow, QDialog, QWidget {
    background-color: $window_bg;
    color: $window_fg;
}
QLabel {
    background-color: transparent;
}
QLabel#sectionHeading {
    font-size: 11pt;
    font-weight: 600;
    color: $heading_fg;
}
QLabel#secondaryText {
    font-size: 9pt;
    color: $secondary_fg;
}
QStatusBar {
    background-color: $status_bg;
    border-top: 1px solid $border;
}
QLabel[statusState="busy"] {
    color: $status_busy;
}
QLabel[statusState="success"] {
    color: $status_success;
}
QLabel[statusState="error"] {
    color: $status_error;
    font-weight: 600;
}
QWidget#originalView {
    background-color: $original_bg;
    color: $original_fg;
    border: none;
    border-radius: 5px;
}
QFrame#comparisonViewport {
    background-color: $surface_bg;
    border: 1px solid $border;
    border-radius: 6px;
}
QPlainTextEdit, QTextBrowser, QComboBox {
    background-color: $surface_bg;
    color: $input_fg;
    border: 1px solid $border;
    border-radius: 6px;
    padding: 4px 8px;
}
QPlainTextEdit:focus, QComboBox:focus {
    border-color: $focus_border;
}
QPlainTextEdit#latexEditor {
    padding: 8px 10px;
    selection-background-color: $editor_sel_bg;
    selection-color: $editor_sel_fg;
}
QPlainTextEdit#latexEditor:focus {
    border: 1.5px solid $editor_focus;
}
QComboBox QAbstractItemView {
    background-color: $surface_bg;
    color: $input_fg;
    selection-background-color: $popup_sel_bg;
    selection-color: $popup_sel_fg;
}
QPushButton {
    background-color: $surface_bg;
    color: $input_fg;
    border: 1px solid $border;
    border-radius: 6px;
    padding: 5px 12px;
}
QPushButton:hover {
    background-color: $btn_hover_bg;
    border-color: $btn_hover_border;
}
QPushButton:disabled {
    background-color: $btn_disabled_bg;
    color: $btn_disabled_fg;
    border-color: $btn_disabled_border;
}
QPushButton#primaryButton {
    background-color: $primary_bg;
    color: $primary_fg;
    border: 1px solid $primary_border;
    font-weight: 600;
}
QPushButton#primaryButton:hover {
    background-color: $primary_hover_bg;
}
QPushButton#primaryButton:disabled {
    background-color: $primary_disabled_bg;
    color: $primary_disabled_fg;
    border-color: $primary_disabled_bg;
}
QPushButton#iconButton {
    padding: 2px 0px;
    font-weight: 600;
}
QFrame#toolbarSeparator {
    background-color: $border;
    max-width: 1px;
}
QFrame#sectionSeparator {
    background-color: $border;
    max-height: 1px;
}
QTabWidget::pane {
    border: 1px solid $border;
    border-radius: 6px;
    background-color: $surface_bg;
}
QTabBar::tab {
    background-color: $tab_bg;
    color: $tab_fg;
    border: 1px solid $border;
    border-bottom: none;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    padding: 5px 12px;
    margin-right: 2px;
}
QTabBar::tab:selected {
    background-color: $surface_bg;
    color: $heading_fg;
    font-weight: 600;
}
QFrame#modelCard {
    border: 1px solid $border;
    border-radius: 6px;
    background-color: $surface_bg;
}
QLabel#statusBadge {
    background-color: $badge_bg;
    color: $badge_fg;
    border-radius: 9px;
    padding: 2px 8px;
    font-size: 9pt;
    font-weight: 600;
}
QSplitter::handle {
    background-color: $splitter_bg;
    width: 4px;
    height: 4px;
}
QToolTip {
    background-color: $surface_bg;
    color: $heading_fg;
    border: 1px solid $tooltip_border;
    padding: 4px 6px;
}
QScrollBar:vertical, QScrollBar:horizontal {
    background-color: $scroll_bg;
    width: 10px;
    height: 10px;
    margin: 0;
}
QScrollBar::handle:vertical, QScrollBar::handle:horizontal {
    background-color: $scroll_handle;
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
    border: 1px solid $check_border;
    border-radius: 4px;
    background-color: $surface_bg;
}
QCheckBox::indicator:checked {
    background-color: $accent;
    border-color: $accent;
}
QSlider::groove:horizontal {
    height: 4px;
    background-color: $groove_bg;
    border-radius: 2px;
}
QSlider::handle:horizontal {
    width: 14px;
    height: 14px;
    margin: -5px 0;
    border-radius: 7px;
    background-color: $accent;
}
QProgressBar {
    border: 1px solid $border;
    border-radius: 4px;
    background-color: $progress_bg;
    text-align: center;
}
QProgressBar::chunk {
    background-color: $accent;
    border-radius: 3px;
}
QMenu {
    background-color: $surface_bg;
    color: $input_fg;
    border: 1px solid $border;
}
QMenu::item:selected {
    background-color: $menu_sel_bg;
    color: $menu_sel_fg;
}
""")

_LIGHT_QSS = _QSS_TEMPLATE.substitute(_LIGHT_PALETTE)
_DARK_QSS = _QSS_TEMPLATE.substitute(_DARK_PALETTE)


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
