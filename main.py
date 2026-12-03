"""
This is the startup module/entry point.

RUN THIS FILE ONLY TO START THE APPLICATION. DONT RUN ANY OTHER FILE (or else the code wont run!)
"""

# Imports
import sys

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

from core.fonts import load_app_font
from ui.main_window import MainWindow


# Main app start
def main() -> None:

    # Create the application instance
    app = QApplication(sys.argv)

    # Load the bundled Inter font and make it the app-wide default
    # (must happen before MainWindow is built - widgets pick up the
    # application font at construction time, not retroactively)
    family = load_app_font()
    app.setFont(QFont(family, 10))

    # Construct and show the main window
    window = MainWindow()
    window.show()

    # Enter the Qt event loop
    sys.exit(app.exec())


# Run main if this file is run directly
if __name__ == "__main__":
    main()
