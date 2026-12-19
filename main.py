"""Entry point for the Metalstorm Live Stats Tracker desktop app."""

import sys

from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication

from metalstorm.core.catalog import ASSETS_DIR
from metalstorm.ui import DARK_QSS, MetalstormTrackerWindow


def main() -> None:
    app = QApplication(sys.argv)
    app.setStyleSheet(DARK_QSS)

    icon_path = ASSETS_DIR / "app_icon.ico"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    window = MetalstormTrackerWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
