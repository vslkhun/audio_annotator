"""Main entry point for MeiteiAnnotator."""

import sys
from pathlib import Path
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt

from .app import MainWindow
from .utils.logging_config import setup_logging
from qt_material import apply_stylesheet

# Setup logging
setup_logging(log_level=10)  # DEBUG level

# Enable high DPI scaling
QApplication.setHighDpiScaleFactorRoundingPolicy(
    Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
)


def main():
    """Main entry point."""
    app = QApplication(sys.argv)
    app.setApplicationName("MeiteiAnnotator")
    app.setOrganizationName("MeiteiAnnotator")

    # Set style (optional - can use system default)
    # app.setStyle("Fusion")
    # app.setStyle("macOS")
    # app.setStyle("Motif")
    apply_stylesheet(app, theme='dark_cyan.xml')
    app.setStyle("macOS")
    # Create and show main window
    window = MainWindow()
    window.show()

    # Run application
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

