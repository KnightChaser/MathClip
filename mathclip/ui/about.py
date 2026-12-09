"""About dialog displaying version, project links, and third-party notices."""

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices, QIcon
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTabWidget,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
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
        self.resize(520, 360)
        self.setMinimumSize(440, 300)
        self._on_check_updates = on_check_updates

        icon_path = Path(__file__).resolve().parent.parent / "assets" / "mathclip.ico"
        icon_label = QLabel(self)
        icon_label.setPixmap(QIcon(str(icon_path)).pixmap(56, 56))

        title = QLabel(APP_NAME, self)
        title.setObjectName("sectionHeading")
        version_badge = QLabel(f"Version {APP_VERSION}", self)
        version_badge.setObjectName("statusBadge")
        title_row = QHBoxLayout()
        title_row.setSpacing(8)
        title_row.addWidget(title)
        title_row.addWidget(version_badge)
        title_row.addStretch()

        developer = QLabel(f"Developer: {APP_DEVELOPER}", self)
        developer.setObjectName("secondaryText")
        description = QLabel(APP_DESCRIPTION, self)
        description.setWordWrap(True)

        info_col = QVBoxLayout()
        info_col.setSpacing(4)
        info_col.addLayout(title_row)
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

        overview_tab = QWidget(self)
        overview_layout = QVBoxLayout(overview_tab)
        overview_layout.setContentsMargins(12, 12, 12, 12)
        overview_layout.setSpacing(12)
        overview_layout.addLayout(top)
        overview_layout.addWidget(links)
        overview_layout.addStretch()

        notices_tab = QWidget(self)
        notices_layout = QVBoxLayout(notices_tab)
        notices_layout.setContentsMargins(8, 8, 8, 8)
        notices = QTextBrowser(notices_tab)
        notices.setOpenExternalLinks(True)
        notices.setMarkdown(load_third_party_notices())
        notices_layout.addWidget(notices, 1)

        tabs = QTabWidget(self)
        tabs.addTab(overview_tab, "Overview")
        tabs.addTab(notices_tab, "Third-party notices")

        separator = QFrame(self)
        separator.setObjectName("sectionSeparator")
        separator.setFixedHeight(1)

        updates_button = QPushButton("Check for updates", self)
        updates_button.setObjectName("primaryButton")
        updates_button.clicked.connect(self._check_updates)
        close_button = QPushButton("Close", self)
        close_button.setDefault(True)
        close_button.clicked.connect(self.accept)

        buttons = QHBoxLayout()
        buttons.addWidget(updates_button)
        buttons.addStretch()
        buttons.addWidget(close_button)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(10)
        layout.addWidget(tabs, 1)
        layout.addWidget(separator)
        layout.addLayout(buttons)

    def _check_updates(self) -> None:
        if self._on_check_updates is not None:
            self._on_check_updates()
            return
        QDesktopServices.openUrl(QUrl(RELEASES_URL))
