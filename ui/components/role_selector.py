"""Two interactive role-selection cards (Volunteer / Organization Admin)
shared by the login and signup pages, so the selection behavior and
visuals can't drift between the two screens."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from core.enums import AccountType
from styles.theme import tokens
from ui.components.icon_glyph import IconGlyph
from ui.components.motion import apply_hover_elevation


class _RoleCard(QFrame):
    clicked = Signal()

    def __init__(self, icon_kind: str, title: str, body: str, parent=None):
        super().__init__(parent)
        self.setObjectName("RoleCard")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setCursor(Qt.PointingHandCursor)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(8)

        self._icon = IconGlyph(icon_kind, size=22, color=tokens()["text_secondary"])
        layout.addWidget(self._icon)

        title_label = QLabel(title)
        title_label.setObjectName("RoleCardTitle")
        layout.addWidget(title_label)

        body_label = QLabel(body)
        body_label.setObjectName("RoleCardBody")
        body_label.setWordWrap(True)
        layout.addWidget(body_label)

        apply_hover_elevation(self, color=tokens()["accent"], max_blur=18)

    def set_selected(self, selected: bool) -> None:
        self.setProperty("selected", "true" if selected else "false")
        self._icon.set_color(tokens()["accent"] if selected else tokens()["text_secondary"])
        # Qt only evaluates a QSS dynamic-property selector (here,
        # RoleCard[selected="true"]) once, when the widget is first styled -
        # changing the property afterward needs this unpolish/polish pair to
        # force Qt to re-match the stylesheet against the new value.
        self.style().unpolish(self)
        self.style().polish(self)

    def mousePressEvent(self, event) -> None:
        super().mousePressEvent(event)
        self.clicked.emit()


class RoleSelector(QWidget):
    type_selected = Signal(object)  # AccountType

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        self._volunteer_card = _RoleCard("profile", "Volunteer", "Find and apply to opportunities")
        self._org_card = _RoleCard("people", "Organization Admin", "Publish and manage opportunities")

        self._volunteer_card.clicked.connect(lambda: self._select(AccountType.VOLUNTEER))
        self._org_card.clicked.connect(lambda: self._select(AccountType.ORG_ADMIN))

        layout.addWidget(self._volunteer_card)
        layout.addWidget(self._org_card)

        self._selected_type = AccountType.VOLUNTEER
        self._volunteer_card.set_selected(True)
        self._org_card.set_selected(False)

    def _select(self, account_type: AccountType) -> None:
        self._selected_type = account_type
        self._volunteer_card.set_selected(account_type == AccountType.VOLUNTEER)
        self._org_card.set_selected(account_type == AccountType.ORG_ADMIN)
        self.type_selected.emit(account_type)

    def set_selected(self, account_type: AccountType) -> None:
        self._select(account_type)

    def selected_type(self) -> AccountType:
        return self._selected_type
