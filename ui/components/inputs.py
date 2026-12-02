from PySide6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QVBoxLayout, QWidget

from ui.components.buttons import PillButton


class LabeledInput(QWidget):
    """A small QLabel + QLineEdit stack used throughout the auth and
    profile forms, so every field gets the same label styling for free."""

    def __init__(self, label: str, placeholder: str = "", parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        self.label = QLabel(label)
        self.label.setObjectName("FieldLabel")
        layout.addWidget(self.label)

        self.field = QLineEdit()
        self.field.setPlaceholderText(placeholder)
        self.field.setAccessibleName(label)
        layout.addWidget(self.field)

    def text(self) -> str:
        return self.field.text()

    def set_text(self, value: str) -> None:
        self.field.setText(value)

    def clear(self) -> None:
        self.field.clear()

    def set_label(self, text: str) -> None:
        self.label.setText(text)
        self.field.setAccessibleName(text)

    def set_placeholder(self, text: str) -> None:
        self.field.setPlaceholderText(text)


class PasswordField(QWidget):
    """A password QLineEdit with a Show/Hide toggle button."""

    def __init__(self, label: str, placeholder: str = "Password", parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        field_label = QLabel(label)
        field_label.setObjectName("FieldLabel")
        layout.addWidget(field_label)

        row = QHBoxLayout()
        row.setSpacing(8)

        self.field = QLineEdit()
        self.field.setPlaceholderText(placeholder)
        self.field.setEchoMode(QLineEdit.Password)
        self.field.setAccessibleName(label)
        row.addWidget(self.field)

        self.toggle_btn = PillButton("Show", variant="ghost")
        self.toggle_btn.setFixedWidth(64)
        self.toggle_btn.setToolTip("Show or hide the password")
        self.toggle_btn.clicked.connect(self._toggle_visibility)
        row.addWidget(self.toggle_btn)

        layout.addLayout(row)

    def _toggle_visibility(self) -> None:
        if self.field.echoMode() == QLineEdit.Password:
            self.field.setEchoMode(QLineEdit.Normal)
            self.toggle_btn.setText("Hide")
        else:
            self.field.setEchoMode(QLineEdit.Password)
            self.toggle_btn.setText("Show")

    def text(self) -> str:
        return self.field.text()

    def clear(self) -> None:
        self.field.clear()
        self.field.setEchoMode(QLineEdit.Password)
        self.toggle_btn.setText("Show")
