import os

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QHBoxLayout,
    QMainWindow,
    QWidget,
    QStackedWidget
)

from pages import login_page

# Main window class
class MainWindow(QMainWindow):

    def __init__(self) -> None:

        super().__init__()
        self.setWindowTitle("FBLA Project 2027")
        self.resize(1000, 600)

        # Set window icon
        self.setWindowIcon(QIcon("assets/logo.png"))

        # Main widget
        central_widget = QStackedWidget()
        self.setCentralWidget(central_widget)
        root_layout = QHBoxLayout(central_widget)
        root_layout.setContentsMargins(0, 0, 0, 0)

        # Add pages
        login_page = LoginPage()
        central_widget.addWidget()

    def load_styles(self) -> None:
        # Load and apply the QSS file for the chosen theme. Falls back to
        # dark theme if the requested file is missing.
        # Determine theme preference from the data handler

        preferred_theme = self.data.get_preference("theme", "dark").lower()
        # Map themes to QSS filenames
        theme_files = {
            "dark": "style.qss",
            "light": "style_light.qss",
        }

        # Resolve the filename or fall back to dark theme
        qss_file = theme_files.get(preferred_theme, "style.qss")
        qss_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), qss_file)
        if os.path.exists(qss_path):
            try:
                with open(qss_path, "r", encoding="utf8") as fh:
                    qss = fh.read()
                self.setStyleSheet(qss)
            except Exception:
                # Fallback to no style if reading fails
                self.setStyleSheet("")
        else:
            # If the file does not exist, clear styles
            self.setStyleSheet("")

