"""The dashboard sidebar: collapsible, icon-led navigation with an
animated active indicator, and a footer holding the signed-in user's
avatar, the theme toggle, and log out.

Collapsing animates a real width property (QPropertyAnimation), not a
QSS trick - Qt Style Sheets have no transition support.
"""

from dataclasses import dataclass

from PySide6.QtCore import Property, QEasingCurve, QPropertyAnimation, QSize, Qt, Signal
from PySide6.QtWidgets import QButtonGroup, QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from ui.components.avatar import Avatar
from ui.components.buttons import PillButton
from ui.components.icon_glyph import IconButton, icon
from ui.components.motion import is_motion_enabled
from styles.theme import tokens

EXPANDED_WIDTH = 248
COLLAPSED_WIDTH = 76


@dataclass
class SidebarItem:
    key: str
    label: str
    enabled: bool = True
    icon: str = "overview"


class _NavButton(PillButton):
    """A sidebar nav button whose icon recolors to the accent color when
    checked, since a QIcon's pixmap is otherwise static."""

    def __init__(self, label: str, icon_kind: str, parent=None):
        super().__init__(label, variant="sidebar", parent=parent, elevated=False)
        self._icon_kind = icon_kind
        self._full_label = label
        self.setCheckable(True)
        self.setIconSize(QSize(18, 18))
        self._refresh_icon()
        self.toggled.connect(lambda _checked: self._refresh_icon())

    def set_collapsed(self, collapsed: bool) -> None:
        self.setText("" if collapsed else self._full_label)
        self.setToolTip(self._full_label if collapsed else "")

    def set_label(self, label: str) -> None:
        self._full_label = label
        if self.text():
            self.setText(label)

    def _refresh_icon(self) -> None:
        t = tokens()
        color = t["accent"] if self.isChecked() else t["sidebar_text"]
        self.setIcon(icon(self._icon_kind, 18, color))


class Sidebar(QFrame):
    """Items with enabled=False are labeled "(Soon)" but stay clickable -
    clicking one still emits item_selected, and the owning dashboard
    routes it to an honest "coming soon" page instead of either hiding
    the feature or faking it as working."""

    item_selected = Signal(str)

    def __init__(self, header_title: str, items: list[SidebarItem], on_log_out=None, parent=None):
        super().__init__(parent)
        self.setObjectName("Sidebar")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self._collapsed = False
        self._width = EXPANDED_WIDTH
        self.setFixedWidth(self._width)

        self._width_animation = QPropertyAnimation(self, b"sidebarWidth", self)
        self._width_animation.setDuration(220)
        self._width_animation.setEasingCurve(QEasingCurve.OutCubic)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(16, 24, 16, 16)
        outer.setSpacing(4)

        header_row = QHBoxLayout()
        header_row.setSpacing(8)
        # objectName + QSS (not an inline stylesheet baked in at construction
        # time) so the mark's color actually updates when the theme toggles
        # later, instead of staying stuck at whatever tokens() returned here.
        self._mark = QLabel("S")
        self._mark.setObjectName("SidebarMark")
        self._mark.setFixedSize(28, 28)
        self._mark.setAttribute(Qt.WA_StyledBackground, True)
        self._mark.setAlignment(Qt.AlignCenter)
        header_row.addWidget(self._mark)
        self._header_label = QLabel(header_title)
        self._header_label.setObjectName("SidebarHeader")
        self._header_label.setWordWrap(True)
        header_row.addWidget(self._header_label, stretch=1)
        outer.addLayout(header_row)
        outer.addSpacing(18)

        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._buttons: dict[str, _NavButton] = {}
        self._base_labels: dict[str, str] = {}

        for item in items:
            base_label = item.label if item.enabled else f"{item.label} (Soon)"
            self._base_labels[item.key] = base_label
            btn = _NavButton(base_label, item.icon)
            btn.clicked.connect(lambda _checked=False, k=item.key: self.item_selected.emit(k))
            self._group.addButton(btn)
            self._buttons[item.key] = btn
            outer.addWidget(btn)

        outer.addStretch()

        footer_divider = QFrame()
        footer_divider.setObjectName("SidebarDivider")
        footer_divider.setFixedHeight(1)
        footer_divider.setAttribute(Qt.WA_StyledBackground, True)
        outer.addWidget(footer_divider)
        outer.addSpacing(10)

        user_row = QHBoxLayout()
        user_row.setSpacing(10)
        self._avatar = Avatar("?", size=32)
        user_row.addWidget(self._avatar)
        name_box = QVBoxLayout()
        name_box.setSpacing(0)
        self._user_name_label = QLabel("")
        self._user_name_label.setObjectName("CardTitle")
        self._user_role_label = QLabel("")
        self._user_role_label.setObjectName("CardMeta")
        name_box.addWidget(self._user_name_label)
        name_box.addWidget(self._user_role_label)
        self._name_box_widget = QWidget()
        self._name_box_widget.setLayout(name_box)
        user_row.addWidget(self._name_box_widget, stretch=1)
        outer.addLayout(user_row)
        outer.addSpacing(8)

        controls_row = QHBoxLayout()
        controls_row.setSpacing(6)
        self.theme_btn = IconButton("moon", tooltip="Toggle light/dark theme")
        controls_row.addWidget(self.theme_btn)
        self.motion_btn = IconButton("motion", tooltip="Toggle reduced motion")
        controls_row.addWidget(self.motion_btn)
        controls_row.addStretch()
        self.collapse_btn = IconButton("chevron_left", tooltip="Collapse sidebar")
        self.collapse_btn.clicked.connect(self.toggle_collapsed)
        controls_row.addWidget(self.collapse_btn)
        outer.addLayout(controls_row)

        if on_log_out is not None:
            logout_btn = PillButton("Log Out", variant="secondary")
            logout_btn.clicked.connect(on_log_out)
            outer.addSpacing(8)
            outer.addWidget(logout_btn)
            self._logout_btn = logout_btn
        else:
            self._logout_btn = None

    # ---------- width animation plumbing ----------

    def _get_sidebar_width(self) -> int:
        return self._width

    def _set_sidebar_width(self, value: int) -> None:
        self._width = value
        self.setFixedWidth(value)

    sidebarWidth = Property(int, _get_sidebar_width, _set_sidebar_width)

    def toggle_collapsed(self) -> None:
        self._collapsed = not self._collapsed
        target = COLLAPSED_WIDTH if self._collapsed else EXPANDED_WIDTH

        self._header_label.setVisible(not self._collapsed)
        self._name_box_widget.setVisible(not self._collapsed)
        self.collapse_btn.set_kind("chevron_right" if self._collapsed else "chevron_left")
        for button in self._buttons.values():
            button.set_collapsed(self._collapsed)
        if self._logout_btn is not None:
            self._logout_btn.setText("" if self._collapsed else "Log Out")

        if is_motion_enabled():
            self._width_animation.stop()
            self._width_animation.setStartValue(self._width)
            self._width_animation.setEndValue(target)
            self._width_animation.start()
        else:
            self._set_sidebar_width(target)

    # ---------- public API ----------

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
        label = f"{base_label} ({count})" if count > 0 else base_label
        button.set_label(label)

    def set_user(self, name: str, role_label: str) -> None:
        self._avatar.set_text(name)
        self._user_name_label.setText(name)
        self._user_role_label.setText(role_label)

    def set_theme_icon(self, kind: str, tooltip: str) -> None:
        self.theme_btn.set_kind(kind)
        self.theme_btn.setToolTip(tooltip)

    def set_motion_icon_state(self, reduced: bool) -> None:
        self.motion_btn.setToolTip("Motion reduced - click to re-enable" if reduced else "Reduce motion")
