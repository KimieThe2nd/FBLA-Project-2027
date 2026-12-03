from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout

from ui.components.buttons import PillButton


class Card(QFrame):
    """A surface-colored, rounded-corner panel used to group content."""

    def __init__(self, object_name: str = "Card", parent=None):
        super().__init__(parent)
        self.setObjectName(object_name)
        self.setAttribute(Qt.WA_StyledBackground, True)


class PathwayCard(Card):
    """One of the two homepage "pathway" cards (Volunteer / Organization)."""

    activated = Signal()

    def __init__(self, title: str, body: str, button_label: str, parent=None):
        super().__init__(object_name="PathwayCard", parent=parent)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 28, 28, 28)
        layout.setSpacing(12)

        title_label = QLabel(title)
        title_label.setObjectName("CardTitle")
        title_label.setWordWrap(True)
        layout.addWidget(title_label)

        body_label = QLabel(body)
        body_label.setObjectName("CardBody")
        body_label.setWordWrap(True)
        layout.addWidget(body_label)

        layout.addStretch()

        button = PillButton(button_label, variant="primary")
        button.clicked.connect(self.activated.emit)
        layout.addWidget(button)


class StatCard(Card):
    """A dashboard overview metric: a big value, a label, and an optional
    one-line hint. The value is always set from a real computed number by
    the caller - never hardcoded here."""

    def __init__(self, label: str, value, hint: str = "", parent=None):
        super().__init__(object_name="StatCard", parent=parent)
        # Without this, a row of StatCards sized only by sizeHint() lets
        # whichever card has the longest label/hint get squeezed narrower
        # than its text needs the moment the window isn't extra-wide,
        # wrapping awkwardly while its shorter siblings stay roomy.
        self.setMinimumWidth(190)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(4)

        self._value_label = QLabel(str(value))
        self._value_label.setObjectName("StatValue")
        layout.addWidget(self._value_label)

        label_widget = QLabel(label)
        label_widget.setObjectName("StatLabel")
        label_widget.setWordWrap(True)
        layout.addWidget(label_widget)

        self._hint_label = None
        if hint:
            self._hint_label = QLabel(hint)
            self._hint_label.setObjectName("CardMeta")
            self._hint_label.setWordWrap(True)
            layout.addWidget(self._hint_label)

    def set_value(self, value) -> None:
        self._value_label.setText(str(value))


class FeaturedOpportunityCard(Card):
    """A read-only preview card for the homepage's featured opportunities
    section. No action button - applying requires an account and the
    opportunity system itself ships in a later phase, so this is
    intentionally informational only."""

    def __init__(self, title: str, organization: str, category: str, location: str, parent=None):
        super().__init__(object_name="FeaturedCard", parent=parent)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(6)

        category_label = QLabel(category.upper())
        category_label.setObjectName("CardMeta")
        layout.addWidget(category_label)

        title_label = QLabel(title)
        title_label.setObjectName("CardTitle")
        title_label.setWordWrap(True)
        layout.addWidget(title_label)

        org_label = QLabel(organization)
        org_label.setObjectName("CardBody")
        layout.addWidget(org_label)

        location_label = QLabel(location)
        location_label.setObjectName("CardMeta")
        layout.addWidget(location_label)
