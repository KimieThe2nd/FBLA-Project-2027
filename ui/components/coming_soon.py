from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget


class ComingSoonPage(QWidget):
    """Honest placeholder for a sidebar section whose real functionality
    isn't built yet, used instead of a dead button or faked data."""

    def __init__(self, feature_name: str, phase_label: str, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(10)

        title = QLabel(feature_name)
        title.setObjectName("SectionHeading")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        body = QLabel(f"{feature_name} is planned for {phase_label} and isn't built yet.")
        body.setObjectName("CardBody")
        body.setAlignment(Qt.AlignCenter)
        body.setWordWrap(True)
        body.setMaximumWidth(360)
        layout.addWidget(body, 0, Qt.AlignHCenter)
