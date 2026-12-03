"""Notification Center, shared by both dashboards. Notifications persist
in data/notifications.json and are created by the dashboards themselves
right after a successful action (a new application, a decision, a
withdrawal, or verified hours) - see volunteer_dashboard.py / org_dashboard.py."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QScrollArea, QVBoxLayout, QWidget

from models.notification import Notification
from models.user import User
from services.notification_service import NotificationService
from ui.components import PillButton


class NotificationsPage(QWidget):
    unread_count_changed = Signal(int)

    def __init__(self, notification_service: NotificationService | None = None, parent=None):
        super().__init__(parent)
        self._notifications = notification_service or NotificationService()
        self._user: User | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 36, 40, 36)
        layout.setSpacing(16)

        header = QHBoxLayout()
        title = QLabel("Notifications")
        title.setObjectName("DashboardPageTitle")
        header.addWidget(title)
        header.addStretch()
        mark_all_btn = PillButton("Mark All Read", variant="secondary")
        mark_all_btn.clicked.connect(self._handle_mark_all_read)
        header.addWidget(mark_all_btn)
        layout.addLayout(header)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.viewport().setAutoFillBackground(False)
        scroll.setFrameShape(QFrame.NoFrame)
        layout.addWidget(scroll)

        container = QWidget()
        scroll.setWidget(container)
        container.setAutoFillBackground(False)
        self._list_layout = QVBoxLayout(container)
        self._list_layout.setSpacing(10)
        self._list_layout.setAlignment(Qt.AlignTop)

    def set_user(self, user: User) -> None:
        self._user = user
        self.refresh()

    def refresh(self) -> None:
        if self._user is None:
            return
        while self._list_layout.count():
            item = self._list_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        notifications = self._notifications.list_for_user(self._user.user_id)
        for notification in notifications:
            self._list_layout.addWidget(self._build_row(notification))
        if not notifications:
            empty = QLabel("You're all caught up - nothing here yet.")
            empty.setObjectName("CardBody")
            self._list_layout.addWidget(empty)

        # Emitted on every refresh (not just after mark-read) so the
        # sidebar badge and topbar bell dot stay correct even when the
        # change that affected the count happened elsewhere, e.g. a new
        # notification arriving from an action on another page.
        self.unread_count_changed.emit(self._notifications.unread_count(self._user.user_id))

    def _build_row(self, notification: Notification) -> QFrame:
        row = QFrame()
        # Reuses the two existing row styles to signal read/unread (read =
        # the quieter ApplicationRow look, unread = the more prominent
        # OpportunityRow look) instead of introducing a third QSS variant.
        row.setObjectName("ApplicationRow" if notification.read else "OpportunityRow")
        row.setAttribute(Qt.WA_StyledBackground, True)
        layout = QVBoxLayout(row)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(4)

        header = QHBoxLayout()
        title_label = QLabel(notification.title)
        title_label.setObjectName("CardTitle")
        header.addWidget(title_label)
        header.addStretch()
        if not notification.read:
            unread_badge = QLabel("New")
            unread_badge.setObjectName("StatusBadge")
            unread_badge.setProperty("status", "published")
            header.addWidget(unread_badge)
        layout.addLayout(header)

        message = QLabel(notification.message)
        message.setObjectName("CardBody")
        message.setWordWrap(True)
        layout.addWidget(message)

        meta = QLabel(notification.created_at[:16].replace("T", " "))
        meta.setObjectName("CardMeta")
        layout.addWidget(meta)

        if not notification.read:
            action_row = QHBoxLayout()
            mark_btn = PillButton("Mark Read", variant="ghost")
            mark_btn.clicked.connect(lambda _=False, n=notification: self._handle_mark_read(n))
            action_row.addWidget(mark_btn)
            action_row.addStretch()
            layout.addLayout(action_row)

        return row

    def _handle_mark_read(self, notification: Notification) -> None:
        self._notifications.mark_read(notification)
        self.refresh()

    def _handle_mark_all_read(self) -> None:
        if self._user is None:
            return
        self._notifications.mark_all_read(self._user.user_id)
        self.refresh()
