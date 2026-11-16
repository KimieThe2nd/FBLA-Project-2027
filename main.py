"""
This is the startup module/entry point.

RUN THIS FILE ONLY TO START THE APPLICATION. DONT RUN ANY OTHER FILE (or else the code wont run!)
"""

# Imports
import sys
from ui.main_window import MainWindow
from PySide6.QtGui import QIcon

from PySide6.QtWidgets import (
    QApplication,
)

# Main app start
def main() -> None:

    # Create the application instance
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon("assets/logo.png"))

    # Construct and show the main window
    window = MainWindow()
    window.show()

    # Enter the Qt event loop
    sys.exit(app.exec())

# Run main if this file is run directly
if __name__ == "__main__":
    main()
    #end of program
    
