"""Image preprocessing adjustments dialog for retrying OCR."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from ..ocr import PreprocessingOptions, preprocess_image
from .image_view import OriginalImageView
from .panels import build_comparison_panel


class AdjustmentsDialog(QDialog):
    """Side-by-side original vs. preprocessed preview with live adjustments."""

    def __init__(self, image, initial_options: PreprocessingOptions, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Retry with adjustments")
        self.resize(760, 520)
        self.setMinimumSize(600, 420)
        self._source = image.copy()

        self._original_view = OriginalImageView()
        self._original_view.setMinimumSize(0, 0)
        self._original_view.set_image(self._source)
        self._processed_view = OriginalImageView()
        self._processed_view.setMinimumSize(0, 0)

        previews = QSplitter(Qt.Orientation.Horizontal)
        previews.setChildrenCollapsible(False)
        previews.setHandleWidth(8)
        previews.addWidget(
            build_comparison_panel(
                "Original",
                self._original_view,
                zoom_target=self._original_view,
                side="left",
            )
        )
        previews.addWidget(
            build_comparison_panel(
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
