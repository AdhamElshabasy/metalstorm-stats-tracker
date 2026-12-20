"""Entry point for the Metalstorm Live Stats Tracker desktop app."""

import sys

from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication, QMessageBox

from metalstorm.core.catalog import ASSETS_DIR
from metalstorm.core.session import DEFAULT_SESSION_DIR
from metalstorm.ui import DARK_QSS, MetalstormTrackerWindow
from metalstorm.ui.single_instance import SingleInstanceGuard


def main() -> None:
    app = QApplication(sys.argv)
    app.setStyleSheet(DARK_QSS)

    icon_path = ASSETS_DIR / "app_icon.ico"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    guard = SingleInstanceGuard(DEFAULT_SESSION_DIR)
    if not guard.acquire():
        guard.notify_existing()
        QMessageBox.warning(
            None,
            "Already Running",
            "Metalstorm Live Hangar & Stats Tracker is already running in this folder.\n\n"
            "Only one instance can run per data folder to prevent overwriting or corrupting your saved sessions and history.",
        )
        sys.exit(0)

    app.aboutToQuit.connect(guard.release)

    window = MetalstormTrackerWindow()

    def _bring_to_front() -> None:
        if window.isMinimized():
            window.showNormal()
        window.show()
        window.raise_()
        window.activateWindow()

    guard.start_server(_bring_to_front)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
