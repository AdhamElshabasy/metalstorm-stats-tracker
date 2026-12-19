"""Entry point for the Metalstorm Live Stats Tracker desktop app."""

import sys

from PyQt6.QtWidgets import QApplication

from metalstorm.ui import DARK_QSS, MetalstormTrackerWindow


def main() -> None:
    app = QApplication(sys.argv)
    app.setStyleSheet(DARK_QSS)
    window = MetalstormTrackerWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
