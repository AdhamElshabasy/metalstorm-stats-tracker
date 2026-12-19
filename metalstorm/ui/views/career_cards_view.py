"""Futuristic Career Cards dashboard displaying grouped stats and Hangar Unlock Roadmap."""

from __future__ import annotations

from typing import List, Optional, Tuple

from PyQt6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from metalstorm.core.catalog import AircraftInfo, get_all_aircraft
from metalstorm.core.models import AccountStats
from metalstorm.ui.widgets.aircraft_art import AircraftThumbnail


class _StatTile(QFrame):
    def __init__(self, label: str, value: str, accent: Optional[str] = None, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("StatTile")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 11, 14, 11)
        layout.setSpacing(4)

        lbl = QLabel(label)
        lbl.setObjectName("KpiTitle")
        lbl.setWordWrap(True)
        layout.addWidget(lbl)

        val = QLabel(value)
        color = accent or "#f4f8fc"
        val.setStyleSheet(
            f"font-family: 'Segoe UI', Arial, sans-serif; font-size: 17px; font-weight: 700; color: {color};"
        )
        val.setWordWrap(True)
        layout.addWidget(val)


class _UnlockPreviewCard(QFrame):
    def __init__(self, info: AircraftInfo, badge_text: str, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("AircraftCard")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 8, 12, 8)
        layout.setSpacing(10)

        layout.addWidget(AircraftThumbnail(info.image_path, info.name, width=74, height=42))

        mid = QVBoxLayout()
        mid.setSpacing(2)
        name_lbl = QLabel(info.full_name)
        name_lbl.setStyleSheet("font-size: 14.5px; font-weight: 700; color: #f4f8fc;")
        mid.addWidget(name_lbl)

        role_lbl = QLabel(f"{info.role}  •  HP {info.health}  •  {info.top_speed_ab} km/h")
        role_lbl.setStyleSheet("font-family: 'Segoe UI', Arial, sans-serif; font-size: 12px; color: #b6c8db;")
        mid.addWidget(role_lbl)
        layout.addLayout(mid, stretch=1)

        badge = QLabel(badge_text)
        badge.setObjectName("ChipAccent")
        layout.addWidget(badge)


class CareerCardsView(QWidget):
    """Card-based futuristic display of all career, progression, and account stats."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        outer.addWidget(scroll)

        self._host = QWidget()
        self._layout = QVBoxLayout(self._host)
        self._layout.setContentsMargins(16, 16, 16, 16)
        self._layout.setSpacing(16)
        self._layout.addStretch()
        scroll.setWidget(self._host)

    def set_account(self, account: Optional[AccountStats]) -> None:
        while self._layout.count():
            item = self._layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

        if account is None:
            empty = QLabel("Sign in and refresh to view your career telemetry cards.")
            empty.setStyleSheet("color: #6d7f95; padding: 20px;")
            self._layout.addWidget(empty)
            self._layout.addStretch()
            return

        # 1. Grouped Stat Card Sections
        groups = account.grouped_career_cards()
        for group_title, entries in groups.items():
            self._layout.addWidget(self._build_group_section(group_title, entries))

        # 2. Hangar Unlock Roadmap (uses Hangar Level if available, or highest owned plane HL)
        owned_ids = set(account.owned_by_family.keys())
        all_planes = get_all_aircraft()
        locked_planes = [p for p in all_planes if p.family_id not in owned_ids]

        if locked_planes:
            inferred_hl = account.hangar_level
            if inferred_hl is None and account.aircraft:
                inferred_hl = max(a.info.hangar_level for a in account.aircraft)

            if inferred_hl is not None:
                available_now = [p for p in locked_planes if p.hangar_level <= inferred_hl]
                next_tiers = [p for p in locked_planes if p.hangar_level > inferred_hl]
                next_hl = min((p.hangar_level for p in next_tiers), default=None)
                next_unlocks = [p for p in next_tiers if p.hangar_level == next_hl] if next_hl else []

                roadmap = self._build_unlock_roadmap(
                    inferred_hl,
                    is_exact=(account.hangar_level is not None),
                    hangar_points=account.hangar_points,
                    available_now=available_now,
                    next_hl=next_hl,
                    next_unlocks=next_unlocks,
                )
                self._layout.addWidget(roadmap)

        self._layout.addStretch()

    def _build_group_section(self, title: str, entries: List[Tuple[str, str]]) -> QFrame:
        card = QFrame()
        card.setObjectName("SectionGroupCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 16)
        layout.setSpacing(12)

        hdr = QLabel(title.upper())
        hdr.setObjectName("SectionHeader")
        layout.addWidget(hdr)

        grid = QGridLayout()
        grid.setSpacing(10)
        cols = 4
        for idx, (label, value) in enumerate(entries):
            accent = None
            low = label.lower()
            if "trophy" in low or "trophies" in low:
                accent = "#f0b429"
            elif "win rate" in low or "mvp" in low:
                accent = "#4ade80"
            elif "hangar" in low or "level" in low or "callsign" in low:
                accent = "#5ad9ff"
            grid.addWidget(_StatTile(label, value, accent=accent), idx // cols, idx % cols)

        layout.addLayout(grid)
        return card

    def _build_unlock_roadmap(
        self,
        current_hl: int,
        is_exact: bool,
        hangar_points: Optional[int],
        available_now: List[AircraftInfo],
        next_hl: Optional[int],
        next_unlocks: List[AircraftInfo],
    ) -> QFrame:
        card = QFrame()
        card.setObjectName("SectionGroupCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 16)
        layout.setSpacing(10)

        hl_tag = f"HANGAR LEVEL {current_hl}" if is_exact else f"ESTIMATED HANGAR LEVEL {current_hl}+"
        hp_note = f"  •  {hangar_points:,} Hangar Points" if hangar_points is not None else ""
        hdr = QLabel(f"AIRCRAFT UNLOCK ROADMAP  —  {hl_tag}{hp_note}")
        hdr.setObjectName("SectionHeader")
        layout.addWidget(hdr)

        if available_now:
            sub = QLabel(f"Ready to unlock at or below HL {current_hl} ({len(available_now)} aircraft):")
            sub.setStyleSheet("font-family: 'Segoe UI', Arial, sans-serif; font-size: 12.5px; font-weight: 600; color: #5eeaa0;")
            layout.addWidget(sub)
            grid = QGridLayout()
            grid.setSpacing(8)
            for idx, p in enumerate(available_now[:6]):
                grid.addWidget(_UnlockPreviewCard(p, f"HL {p.hangar_level}"), idx // 2, idx % 2)
            layout.addLayout(grid)

        if next_hl is not None and next_unlocks:
            sub2 = QLabel(f"Next tier — unlocks at Hangar Level {next_hl}:")
            sub2.setStyleSheet("font-family: 'Segoe UI', Arial, sans-serif; font-size: 12.5px; font-weight: 600; color: #6ee2ff; margin-top: 6px;")
            layout.addWidget(sub2)
            grid2 = QGridLayout()
            grid2.setSpacing(8)
            for idx, p in enumerate(next_unlocks[:6]):
                grid2.addWidget(_UnlockPreviewCard(p, f"NEXT: HL {next_hl}"), idx // 2, idx % 2)
            layout.addLayout(grid2)

        return card
