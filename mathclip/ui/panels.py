"""Reusable layout helpers for MathClip comparison panels and toolbars."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


def toolbar_separator() -> QFrame:
    """Return a thin vertical divider for the main toolbar."""
    sep = QFrame()
    sep.setObjectName("toolbarSeparator")
    sep.setFixedSize(1, 20)
    return sep


def build_comparison_panel(
    title: str,
    widget: QWidget,
    action: QWidget | None = None,
    *,
    header_height: int = 32,
    zoom_target=None,
    side: str = "",
) -> QWidget:
    """Wrap a comparison viewport widget with a titled header and optional zoom bar."""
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
    title_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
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
