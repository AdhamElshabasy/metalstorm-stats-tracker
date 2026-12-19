"""Update Available pop-up dialog with streaming download progress bar."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Optional

from PyQt6.QtCore import Qt, QThread, QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from metalstorm import __version__
from metalstorm.core.updater import ReleaseInfo, download_release_exe, get_download_directory
from metalstorm.ui.widgets.animations import RadarWidget


class _DownloadWorker(QThread):
    progress = pyqtSignal(int, int)
    finished_ok = pyqtSignal(object)  # Path
    failed = pyqtSignal(str)

    def __init__(self, release: ReleaseInfo, dest_dir: Path, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._release = release
        self._dest_dir = dest_dir
        self._cancelled = False

    def cancel(self) -> None:
        self._cancelled = True

    def run(self) -> None:
        try:
            saved = download_release_exe(
                self._release,
                dest_dir=self._dest_dir,
                progress_cb=lambda done, total: self.progress.emit(done, total),
                cancel_check=lambda: self._cancelled,
            )
            self.finished_ok.emit(saved)
        except Exception as exc:
            self.failed.emit(str(exc))


class UpdateDialog(QDialog):
    """Modal pop-up notifying the user of a newer GitHub release with in-app download."""

    def __init__(
        self,
        release: ReleaseInfo,
        current_version: str = __version__,
        dest_dir: Optional[Path] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.release = release
        self.current_version = current_version
        self.dest_dir = dest_dir or get_download_directory()
        self.downloaded_path: Optional[Path] = None
        self.should_terminate_app: bool = False
        self._worker: Optional[_DownloadWorker] = None

        self.setWindowTitle(f"Update Available — {release.tag_name}")
        self.setModal(True)
        self.setMinimumSize(520, 380)
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 22)
        root.setSpacing(12)

        # Header row
        hdr = QHBoxLayout()
        hdr.setSpacing(12)
        self.radar = RadarWidget(size=32)
        self.radar.set_mode("active")
        hdr.addWidget(self.radar)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        eyebrow = QLabel("UPDATE AVAILABLE")
        eyebrow.setObjectName("Eyebrow")
        title_col.addWidget(eyebrow)

        title = QLabel(self.release.title)
        title.setStyleSheet("font-size: 17px; font-weight: 700; color: #f4f8fc;")
        title.setWordWrap(True)
        title_col.addWidget(title)
        hdr.addLayout(title_col, stretch=1)
        root.addLayout(hdr)

        # Version comparison pill row
        ver_row = QHBoxLayout()
        ver_row.setSpacing(8)
        cur_chip = QLabel(f"Current: v{self.current_version}")
        cur_chip.setObjectName("Chip")
        ver_row.addWidget(cur_chip)

        arrow = QLabel("→")
        arrow.setStyleSheet("color: #5ad9ff; font-weight: 700; font-size: 15px;")
        ver_row.addWidget(arrow)

        new_chip = QLabel(f"Latest: {self.release.tag_name}")
        new_chip.setObjectName("ChipAccent")
        ver_row.addWidget(new_chip)
        ver_row.addStretch()
        root.addLayout(ver_row)

        # Release notes box
        notes_lbl = QLabel("WHAT'S NEW")
        notes_lbl.setObjectName("KpiTitle")
        root.addWidget(notes_lbl)

        self.notes_box = QPlainTextEdit()
        self.notes_box.setReadOnly(True)
        self.notes_box.setPlainText(
            self.release.notes or "A new version of Metalstorm Live Hangar & Stats Tracker is available."
        )
        self.notes_box.setMaximumHeight(140)
        root.addWidget(self.notes_box)

        # Save folder info
        self.dest_label = QLabel(f"Download location: {self.dest_dir}")
        self.dest_label.setWordWrap(True)
        self.dest_label.setStyleSheet("font-size: 12px; color: #9fb3c8;")
        root.addWidget(self.dest_label)

        # Progress bar + live status (hidden until download starts)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setFixedHeight(22)
        self.progress_bar.setVisible(False)
        root.addWidget(self.progress_bar)

        self.status_label = QLabel("")
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet("font-size: 12.5px; color: #9cd4e8;")
        root.addWidget(self.status_label)

        # Action buttons
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        btn_row.addStretch()

        self.ignore_btn = QPushButton("Ignore")
        self.ignore_btn.setAutoDefault(False)
        self.ignore_btn.setDefault(False)
        self.ignore_btn.clicked.connect(self._on_ignore_or_cancel)
        btn_row.addWidget(self.ignore_btn)

        if self.release.asset_download_url:
            size_mb = (
                f" ({self.release.asset_size_bytes / (1024 * 1024):.1f} MB)"
                if self.release.asset_size_bytes > 0
                else ""
            )
            self.download_btn = QPushButton(f"Download Update{size_mb}")
            self.download_btn.setObjectName("PrimaryButton")
            self.download_btn.setAutoDefault(False)
            self.download_btn.setDefault(False)
            self.download_btn.clicked.connect(self._start_download)
            btn_row.addWidget(self.download_btn)
        else:
            self.download_btn = QPushButton("Open Release Page")
            self.download_btn.setObjectName("PrimaryButton")
            self.download_btn.setAutoDefault(False)
            self.download_btn.setDefault(False)
            self.download_btn.clicked.connect(self._open_release_page)
            btn_row.addWidget(self.download_btn)

        # Post-download buttons (hidden until download succeeds)
        self.exit_only_btn = QPushButton("Close Current App")
        self.exit_only_btn.setAutoDefault(False)
        self.exit_only_btn.setDefault(False)
        self.exit_only_btn.setVisible(False)
        self.exit_only_btn.clicked.connect(self._finish_exit_only)
        btn_row.addWidget(self.exit_only_btn)

        self.launch_and_exit_btn = QPushButton("Launch New Version & Close")
        self.launch_and_exit_btn.setObjectName("PrimaryButton")
        self.launch_and_exit_btn.setAutoDefault(False)
        self.launch_and_exit_btn.setDefault(False)
        self.launch_and_exit_btn.setVisible(False)
        self.launch_and_exit_btn.clicked.connect(self._finish_launch_and_exit)
        btn_row.addWidget(self.launch_and_exit_btn)

        root.addLayout(btn_row)

    def _open_release_page(self) -> None:
        QDesktopServices.openUrl(QUrl(self.release.html_url))
        self.reject()

    def _on_ignore_or_cancel(self) -> None:
        if self._worker is not None and self._worker.isRunning():
            self._worker.cancel()
            self.status_label.setText("Cancelling download...")
            self.ignore_btn.setEnabled(False)
            return
        self.reject()

    def _start_download(self) -> None:
        self.radar.set_mode("syncing")
        self.download_btn.setEnabled(False)
        self.ignore_btn.setText("Cancel")
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.status_label.setStyleSheet("font-size: 12.5px; color: #6ee2ff;")
        self.status_label.setText(f"Downloading {self.release.tag_name}...")

        self._worker = _DownloadWorker(self.release, self.dest_dir, self)
        self._worker.progress.connect(self._on_progress)
        self._worker.finished_ok.connect(self._on_download_complete)
        self._worker.failed.connect(self._on_download_failed)
        self._worker.start()

    def _on_progress(self, downloaded: int, total: int) -> None:
        done_mb = downloaded / (1024 * 1024)
        if total > 0:
            pct = min(100, int((downloaded * 100) / total))
            total_mb = total / (1024 * 1024)
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(pct)
            self.status_label.setText(f"Downloading: {done_mb:.1f} MB / {total_mb:.1f} MB ({pct}%)")
        else:
            self.progress_bar.setRange(0, 0)
            self.status_label.setText(f"Downloading: {done_mb:.1f} MB...")

    def _on_download_complete(self, saved_path: Path) -> None:
        self.downloaded_path = saved_path
        self.should_terminate_app = True
        self.radar.set_mode("active")
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(100)

        self.status_label.setStyleSheet("font-size: 13px; font-weight: 600; color: #5eeaa0;")
        self.status_label.setText(
            f"Download complete! Saved to:\n{saved_path}\n\n"
            "Recommendation: You can safely delete the old version .exe or keep it if you like — "
            "your saved login session (session.json) will carry over automatically.\n"
            "This older version will now close."
        )

        self.ignore_btn.setVisible(False)
        self.download_btn.setVisible(False)
        self.exit_only_btn.setVisible(True)
        self.launch_and_exit_btn.setVisible(True)

    def _on_download_failed(self, err: str) -> None:
        self.radar.set_mode("offline")
        self.download_btn.setEnabled(True)
        self.ignore_btn.setEnabled(True)
        self.ignore_btn.setText("Ignore")
        self.status_label.setStyleSheet("font-size: 12.5px; color: #f87171;")
        self.status_label.setText(f"Download failed: {err}")

    def _finish_launch_and_exit(self) -> None:
        if self.downloaded_path and self.downloaded_path.exists():
            try:
                creationflags = getattr(subprocess, "DETACHED_PROCESS", 0)
                subprocess.Popen([str(self.downloaded_path)], creationflags=creationflags)
            except Exception:
                pass
        self.accept()
        QApplication.quit()

    def _finish_exit_only(self) -> None:
        self.accept()
        QApplication.quit()

    def closeEvent(self, event) -> None:
        if self._worker is not None and self._worker.isRunning():
            self._worker.cancel()
        if self.should_terminate_app:
            QApplication.quit()
        super().closeEvent(event)
