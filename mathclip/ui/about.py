"""About dialog displaying version, project links, and third-party notices."""

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices, QIcon
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
)

from ..version import (
    APP_DESCRIPTION,
    APP_DEVELOPER,
    APP_NAME,
    APP_VERSION,
    RELEASES_URL,
    REPOSITORY_URL,
    load_third_party_notices,
)


class AboutDialog(QDialog):
    """Displays MathClip metadata, links, and third-party attributions."""

    def __init__(
        self,
        parent=None,
        *,
        on_check_updates: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"About {APP_NAME}")
        self.resize(560, 440)
        self.setMinimumSize(460, 360)
        self._on_check_updates = on_check_updates

        icon_path = Path(__file__).resolve().parent.parent / "assets" / "mathclip.ico"
        icon_label = QLabel(self)
        icon_label.setPixmap(QIcon(str(icon_path)).pixmap(48, 48))

        title = QLabel(f"{APP_NAME}  ·  Version {APP_VERSION}", self)
        title.setObjectName("sectionHeading")
        developer = QLabel(f"Developer: {APP_DEVELOPER}", self)
        developer.setObjectName("secondaryText")
        description = QLabel(APP_DESCRIPTION, self)
        description.setWordWrap(True)

        info_col = QVBoxLayout()
        info_col.addWidget(title)
        info_col.addWidget(developer)
        info_col.addWidget(description)

        top = QHBoxLayout()
        top.addWidget(icon_label)
        top.addSpacing(12)
        top.addLayout(info_col, 1)

        links = QLabel(
            f'<a href="{REPOSITORY_URL}">Repository</a>  ·  '
            f'<a href="{RELEASES_URL}">GitHub Releases</a>',
            self,
        )
        links.setOpenExternalLinks(True)

        notices_label = QLabel("Third-party notices", self)
        notices_label.setObjectName("sectionHeading")
        notices = QTextBrowser(self)
        notices.setOpenExternalLinks(True)
        notices.setMarkdown(load_third_party_notices())

        updates_button = QPushButton("Check for updates", self)
        updates_button.clicked.connect(self._check_updates)
        close_button = QPushButton("Close", self)
        close_button.setDefault(True)
        close_button.clicked.connect(self.accept)

        buttons = QHBoxLayout()
        buttons.addWidget(updates_button)
        buttons.addStretch()
        buttons.addWidget(close_button)

        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(links)
        layout.addWidget(notices_label)
        layout.addWidget(notices, 1)
        layout.addLayout(buttons)

    def _check_updates(self) -> None:
        if self._on_check_updates is not None:
            self._on_check_updates()
            return
        QDesktopServices.openUrl(QUrl(RELEASES_URL))
