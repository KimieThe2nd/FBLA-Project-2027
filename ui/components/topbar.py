"""The dashboard top bar: page title/subtitle, global search entry point,
a notification bell with an unread-count dot, and the signed-in user's
avatar."""

from PySide6.QtCore import QPointF, Qt, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from styles.theme import tokens
from ui.components.avatar import Avatar
from ui.components.icon_glyph import IconButton
from ui.components.motion import apply_hover_elevation


class _NotificationBellButton(IconButton):
    def __init__(self, tooltip: str = "Notifications", parent=None):
        super().__init__("bell", tooltip=tooltip, parent=parent)
        self._count = 0

    def set_count(self, count: int) -> None:
        self._count = count
        self.update()

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        if self._count > 0:
            painter = QPainter(self)
            painter.setRenderHint(QPainter.Antialiasing)
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(tokens()["error"]))
            radius = self.width() * 0.15
            painter.drawEllipse(QPointF(self.width() * 0.7, self.height() * 0.28), radius, radius)


class TopBar(QWidget):
    search_requested = Signal()
    notifications_requested = Signal()
    avatar_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("TopBar")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setFixedHeight(68)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(28, 0, 24, 0)
        layout.setSpacing(12)

        title_box = QVBoxLayout()
        title_box.setSpacing(1)
        self.title_label = QLabel()
        self.title_label.setObjectName("TopBarTitle")
        self.subtitle_label = QLabel()
        self.subtitle_label.setObjectName("TopBarSubtitle")
        self.subtitle_label.setVisible(False)
        title_box.addWidget(self.title_label)
        title_box.addWidget(self.subtitle_label)
        layout.addLayout(title_box)
        layout.addStretch()

        self.search_btn = IconButton("search", tooltip="Search (Ctrl+K)")
        self.search_btn.clicked.connect(self.search_requested.emit)
        layout.addWidget(self.search_btn)

        self.bell_btn = _NotificationBellButton(tooltip="Notifications")
        self.bell_btn.clicked.connect(self.notifications_requested.emit)
        layout.addWidget(self.bell_btn)

        self.avatar_btn = QPushButton()
        self.avatar_btn.setObjectName("IconButton")
        self.avatar_btn.setFixedSize(40, 40)
        self.avatar_btn.setCursor(Qt.PointingHandCursor)
        self.avatar_btn.setToolTip("Profile")
        self.avatar_btn.clicked.connect(self.avatar_requested.emit)
        avatar_layout = QHBoxLayout(self.avatar_btn)
        avatar_layout.setContentsMargins(4, 4, 4, 4)
        self._avatar = Avatar("?", size=32)
        # Without this, clicks land on the Avatar child widget instead of
        # bubbling up to avatar_btn (the actual QPushButton), and the
        # button never fires.
        self._avatar.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        avatar_layout.addWidget(self._avatar)
        apply_hover_elevation(self.avatar_btn, color=tokens()["accent"], max_blur=16)
        layout.addWidget(self.avatar_btn)

    def set_title(self, title: str, subtitle: str = "") -> None:
        self.title_label.setText(title)
        self.subtitle_label.setText(subtitle)
        self.subtitle_label.setVisible(bool(subtitle))

    def set_user(self, name: str) -> None:
        self._avatar.set_text(name)

    def set_unread_count(self, count: int) -> None:
        self.bell_btn.set_count(count)
