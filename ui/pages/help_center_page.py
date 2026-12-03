"""Smart Help Center page, shared by both dashboards (parameterized by
role so each shows only its own topics plus the shared ones)."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QLineEdit, QScrollArea, QVBoxLayout, QWidget

from services.help_center_service import HelpCenterService, HelpTopic
from ui.components import PillButton


class HelpCenterPage(QWidget):
    replay_onboarding_requested = Signal()

    def __init__(self, role: str, help_service: HelpCenterService | None = None, parent=None):
        super().__init__(parent)
        self._role = role
        self._help = help_service or HelpCenterService()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 36, 40, 36)
        layout.setSpacing(16)

        header = QHBoxLayout()
        title = QLabel("Help Center")
        title.setObjectName("DashboardPageTitle")
        header.addWidget(title)
        header.addStretch()
        replay_btn = PillButton("Replay Welcome Walkthrough", variant="secondary")
        replay_btn.clicked.connect(self.replay_onboarding_requested.emit)
        header.addWidget(replay_btn)
        layout.addLayout(header)

        self._search = QLineEdit()
        self._search.setPlaceholderText("Search for help, e.g. \"how do I apply\"...")
        self._search.textChanged.connect(self._refresh)
        layout.addWidget(self._search)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.viewport().setAutoFillBackground(False)
        scroll.setFrameShape(QFrame.NoFrame)
        layout.addWidget(scroll)

        container = QWidget()
        scroll.setWidget(container)
        container.setAutoFillBackground(False)
        self._results_layout = QVBoxLayout(container)
        self._results_layout.setSpacing(12)
        self._results_layout.setAlignment(Qt.AlignTop)

        self._refresh()

    def refresh(self) -> None:
        self._refresh()

    def _refresh(self) -> None:
        while self._results_layout.count():
            item = self._results_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        results = self._help.search(self._search.text(), self._role)
        for topic in results:
            self._results_layout.addWidget(self._build_topic_card(topic))

        if not results:
            empty = QLabel("No help topics match that search.")
            empty.setObjectName("CardBody")
            self._results_layout.addWidget(empty)

    def _build_topic_card(self, topic: HelpTopic) -> QFrame:
        card = QFrame()
        card.setObjectName("OpportunityRow")
        card.setAttribute(Qt.WA_StyledBackground, True)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(6)

        question = QLabel(topic.question)
        question.setObjectName("CardTitle")
        question.setWordWrap(True)
        layout.addWidget(question)

        answer = QLabel(topic.answer)
        answer.setObjectName("CardBody")
        answer.setWordWrap(True)
        layout.addWidget(answer)

        return card
