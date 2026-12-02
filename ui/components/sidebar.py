from dataclasses import dataclass

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QButtonGroup, QFrame, QLabel, QVBoxLayout

from ui.components.buttons import PillButton


@dataclass
class SidebarItem:
    key: str
    label: str
    enabled: bool = True


class Sidebar(QFrame):
    """Dashboard sidebar navigation. Items with enabled=False are labeled
    "(Soon)" but stay clickable - clicking one still emits item_selected,
    and the owning dashboard routes it to an honest "coming soon" page
    instead of either hiding the feature or faking it as working."""

    item_selected = Signal(str)

    def __init__(self, header_title: str, items: list[SidebarItem], on_log_out=None, parent=None):
        super().__init__(parent)
        self.setObjectName("Sidebar")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setFixedWidth(240)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 28, 20, 20)
        layout.setSpacing(4)

        header = QLabel(header_title)
        header.setObjectName("SidebarHeader")
        header.setWordWrap(True)
        layout.addWidget(header)
        layout.addSpacing(16)

        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._buttons: dict[str, PillButton] = {}
        self._base_labels: dict[str, str] = {}

        for item in items:
            base_label = item.label if item.enabled else f"{item.label} (Soon)"
            self._base_labels[item.key] = base_label
            btn = PillButton(base_label, variant="sidebar")
            btn.setCheckable(True)
            btn.clicked.connect(lambda _checked=False, k=item.key: self.item_selected.emit(k))
            self._group.addButton(btn)
            self._buttons[item.key] = btn
            layout.addWidget(btn)

        layout.addStretch()

        if on_log_out is not None:
            logout_btn = PillButton("Log Out", variant="secondary")
            logout_btn.clicked.connect(on_log_out)
            layout.addWidget(logout_btn)

    def select(self, key: str) -> None:
        button = self._buttons.get(key)
        if button is not None:
            button.setChecked(True)

    def set_badge(self, key: str, count: int) -> None:
        """Appends an unread-style count to an item's label, e.g.
        "Notifications (3)" - clears back to the base label at count <= 0."""
        button = self._buttons.get(key)
        base_label = self._base_labels.get(key)
        if button is None or base_label is None:
            return
        button.setText(f"{base_label} ({count})" if count > 0 else base_label)
