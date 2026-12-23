"""About dialog displaying creator info and GitHub links."""

from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from metalstorm import __version__
from metalstorm.core.catalog import AIRCRAFT_CATALOG
from metalstorm.core.updater import GITHUB_OWNER, GITHUB_REPO
from metalstorm.ui.widgets.animations import RadarWidget
from metalstorm.ui.widgets.hud_icons import HudCornerFrame

GITHUB_PROFILE_URL = f"https://github.com/{GITHUB_OWNER}"
GITHUB_REPO_URL = f"https://github.com/{GITHUB_OWNER}/{GITHUB_REPO}"


class AboutDialog(QDialog):
    """Sleek HUD About pop-up with creator credit and clickable GitHub links."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"About — Metalstorm Live Tracker v{__version__}")
        self.setModal(True)
        self.setMinimumSize(540, 340)
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 22)
        root.setSpacing(14)

        # Header
        hdr = QHBoxLayout()
        hdr.setSpacing(12)
        radar = RadarWidget(size=36)
        radar.set_mode("active")
        hdr.addWidget(radar)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        eyebrow = QLabel("METALSTORM TELEMETRY")
        eyebrow.setObjectName("Eyebrow")
        title_col.addWidget(eyebrow)

        title = QLabel("Metalstorm Live Hangar & Stats Tracker")
        title.setStyleSheet("font-size: 16.5px; font-weight: 700; color: #f4f8fc;")
        title_col.addWidget(title)
        hdr.addLayout(title_col, stretch=1)

        ver = QLabel(f"v{__version__}")
        ver.setObjectName("ChipAccent")
        hdr.addWidget(ver)
        root.addLayout(hdr)

        # Creator & description card
        info_card = HudCornerFrame(accent="#22d3ee")
        info_card.setObjectName("SectionGroupCard")
        ic_lay = QVBoxLayout(info_card)
        ic_lay.setContentsMargins(16, 14, 16, 14)
        ic_lay.setSpacing(8)

        made_by = QLabel(f"Created by Adham Elshabasy (@{GITHUB_OWNER})")
        made_by.setStyleSheet("font-size: 14.5px; font-weight: 700; color: #6ee2ff;")
        ic_lay.addWidget(made_by)

        desc = QLabel(
            "An open-source, 100% offline Windows desktop companion for Metalstorm "
            "(playmetalstorm.com) featuring live stats tracking, multi-account sessions, "
            f"progression analytics, and a {len(AIRCRAFT_CATALOG)}-aircraft hangar & comparison suite."
        )
        desc.setWordWrap(True)
        desc.setStyleSheet("font-size: 13px; color: #c8dced;")
        ic_lay.addWidget(desc)
        root.addWidget(info_card)

        # Clickable GitHub links
        links_frame = QFrame()
        links_frame.setObjectName("SpecCell")
        lf_lay = QVBoxLayout(links_frame)
        lf_lay.setContentsMargins(14, 12, 14, 12)
        lf_lay.setSpacing(8)

        for label, url in (
            ("GitHub Profile", GITHUB_PROFILE_URL),
            ("Project Repository", GITHUB_REPO_URL),
        ):
            row = QHBoxLayout()
            row.setSpacing(10)
            lbl = QLabel(label.upper())
            lbl.setObjectName("KpiTitle")
            lbl.setFixedWidth(165)
            row.addWidget(lbl)

            link_btn = QPushButton(url.replace("https://", ""))
            link_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            link_btn.setStyleSheet(
                "QPushButton { text-align: left; color: #5ad9ff; background: transparent;"
                "border: none; padding: 2px 4px; font-size: 12.5px; font-weight: 600; }"
                "QPushButton:hover { color: #a5ecff; text-decoration: underline; }"
            )
            link_btn.setAutoDefault(False)
            link_btn.setDefault(False)
            link_btn.clicked.connect(lambda _checked=False, u=url: QDesktopServices.openUrl(QUrl(u)))
            row.addWidget(link_btn, stretch=1)
            lf_lay.addLayout(row)

        root.addWidget(links_frame)

        # Footer Close button
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        close_btn = QPushButton("Close")
        close_btn.setObjectName("PrimaryButton")
        close_btn.setMinimumWidth(100)
        close_btn.setAutoDefault(False)
        close_btn.setDefault(False)
        close_btn.clicked.connect(self.accept)
        btn_row.addWidget(close_btn)
        root.addLayout(btn_row)
