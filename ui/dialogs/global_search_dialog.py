"""Global Search (Ctrl+K): a small modal that searches whatever the
caller gives it and hands back the selected result. Generic on purpose -
each dashboard supplies its own search function and decides what
selecting a result should do."""

from typing import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QLabel, QLineEdit, QListWidget, QListWidgetItem, QVBoxLayout


class GlobalSearchDialog(QDialog):
    def __init__(
        self,
        placeholder: str,
        search_fn: Callable[[str], list[tuple[str, str, object]]],
        parent=None,
    ):
        """search_fn(query) -> list of (title, subtitle, payload). Selecting
        a result (Enter or double-click) accepts the dialog; the caller
        reads `.selected_payload` afterward."""
        super().__init__(parent)
        self._search_fn = search_fn
        self.selected_payload = None

        self.setWindowTitle("Search")
        self.setMinimumSize(420, 360)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(placeholder)
        self.search_input.textChanged.connect(self._refresh_results)
        layout.addWidget(self.search_input)

        self.results_list = QListWidget()
        self.results_list.itemActivated.connect(self._handle_activate)
        layout.addWidget(self.results_list)

        hint = QLabel("Type to search. Press Enter or double-click a result to open it.")
        hint.setObjectName("CardMeta")
        layout.addWidget(hint)

        self.search_input.setFocus()
        self._refresh_results()

    def _refresh_results(self) -> None:
        self.results_list.clear()
        query = self.search_input.text().strip()
        for title, subtitle, payload in self._search_fn(query):
            item = QListWidgetItem(f"{title}\n{subtitle}" if subtitle else title)
            item.setData(Qt.UserRole, payload)
            self.results_list.addItem(item)
        if self.results_list.count() > 0:
            self.results_list.setCurrentRow(0)

    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key_Return, Qt.Key_Enter):
            current = self.results_list.currentItem()
            if current is not None:
                self._handle_activate(current)
                return
        super().keyPressEvent(event)

    def _handle_activate(self, item: QListWidgetItem) -> None:
        self.selected_payload = item.data(Qt.UserRole)
        self.accept()
