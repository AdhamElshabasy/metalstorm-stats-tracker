"""Futuristic Career Cards dashboard with vector HUD logos, mode filters, and Hangar Unlock Roadmap."""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from metalstorm.core.catalog import AircraftInfo, get_all_aircraft
from metalstorm.core.models import AccountStats
from metalstorm.core.ranks import (
    PILOT_RANKS,
    TOTAL_XP_TO_AIR_MARSHAL,
    PilotRank,
    PilotRankProgress,
    compute_pilot_rank_progress,
)
from metalstorm.core.settings import SettingsStore
from metalstorm.ui.widgets.aircraft_art import AircraftThumbnail
from metalstorm.ui.widgets.hud_icons import (
    HudCornerFrame,
    HudIcon,
    icon_kind_for_section,
    icon_kind_for_stat,
)


class _StatTile(QFrame):
    def __init__(self, label: str, value: str, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("StatTile")
        icon_kind, accent = icon_kind_for_stat(label)

        outer = QHBoxLayout(self)
        outer.setContentsMargins(12, 10, 12, 10)
        outer.setSpacing(10)

        outer.addWidget(HudIcon(icon_kind, color=accent, size=30, with_box=True))

        col = QVBoxLayout()
        col.setSpacing(2)

        lbl = QLabel(label)
        lbl.setObjectName("KpiTitle")
        lbl.setWordWrap(True)
        col.addWidget(lbl)

        val = QLabel(value)
        val_color = accent if accent in ("#f5c542", "#22c55e", "#f43f8e", "#22d3ee") else "#f4f8fc"
        val.setStyleSheet(
            f"font-family: 'Segoe UI', Arial, sans-serif; font-size: 17px; font-weight: 700; color: {val_color};"
        )
        val.setWordWrap(True)
        col.addWidget(val)
        outer.addLayout(col, stretch=1)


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


class _PilotRankTile(QFrame):
    """Compact cyber-HUD card representing one of the 21 Metalstorm Pilot Ranks."""

    def __init__(
        self,
        rank: PilotRank,
        state: str,  # "completed", "current", or "locked"
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.rank = rank
        self.state = state

        if state == "current":
            self.setStyleSheet(
                "QFrame { background-color: #102233; border: 1.5px solid #22d3ee; border-radius: 7px; }"
            )
            num_col = "#22d3ee"
            name_col = "#f8fbff"
            sub_col = "#a8d8ec"
        elif state == "completed":
            self.setStyleSheet(
                "QFrame { background-color: #091815; border: 1px solid #1b5239; border-radius: 7px; }"
            )
            num_col = "#5eeaa0"
            name_col = "#e2f5eb"
            sub_col = "#84b59d"
        else:
            self.setStyleSheet(
                "QFrame { background-color: #080e16; border: 1px solid #172331; border-radius: 7px; }"
            )
            num_col = "#5f778f"
            name_col = "#a4b8cc"
            sub_col = "#6d8399"

        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 8, 10, 8)
        lay.setSpacing(4)

        top = QHBoxLayout()
        top.setSpacing(6)
        idx_lbl = QLabel(f"#{rank.index + 1:02d}")
        idx_lbl.setStyleSheet(
            f"font-family: 'Cascadia Code', Consolas, monospace; font-size: 11px; font-weight: 700; color: {num_col};"
        )
        top.addWidget(idx_lbl)

        name_lbl = QLabel(rank.name.upper())
        name_lbl.setStyleSheet(f"font-size: 12.5px; font-weight: 700; color: {name_col}; letter-spacing: 0.4px;")
        top.addWidget(name_lbl, stretch=1)

        if state == "current":
            badge = QLabel("CURRENT")
            badge.setObjectName("ChipGold")
            top.addWidget(badge)
        elif state == "completed":
            badge = QLabel("UNLOCKED")
            badge.setObjectName("ChipOwned")
            top.addWidget(badge)
        else:
            badge = QLabel(rank.level_range_label.upper())
            badge.setObjectName("ChipLocked")
            top.addWidget(badge)
        lay.addLayout(top)

        if rank.max_level is None:
            xp_txt = f"{rank.level_range_label}  •  {rank.xp_start:,}+ XP  •  MAX RANK"
        else:
            xp_txt = f"{rank.level_range_label}  •  {rank.xp_start:,} XP  •  +{rank.xp_to_next:,} to next"
        meta = QLabel(xp_txt)
        meta.setWordWrap(True)
        meta.setStyleSheet(f"font-size: 11px; font-weight: 600; color: {sub_col};")
        lay.addWidget(meta)


class CareerCardsView(QWidget):
    """Card-based futuristic display of all career stats with vector logos and mode filter pills."""

    def __init__(self, settings: Optional[SettingsStore] = None, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._settings = settings
        self._account: Optional[AccountStats] = None
        self._active_filter: str = str(settings.get("career_active_filter", "ALL")) if settings else "ALL"
        self._filter_buttons: Dict[str, QPushButton] = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Top telemetry filter bar
        top_bar = QFrame()
        top_bar.setStyleSheet("background-color: #070a0f; border-bottom: 1px solid #142230;")
        tb_lay = QHBoxLayout(top_bar)
        tb_lay.setContentsMargins(16, 10, 16, 10)
        tb_lay.setSpacing(8)
        tb_lay.addWidget(HudIcon("telemetry", color="#22d3ee", size=24, with_box=True))
        hdr = QLabel(">_ COMBAT TELEMETRY & CAREER")
        hdr.setObjectName("SectionHeader")
        tb_lay.addWidget(hdr)
        tb_lay.addStretch()

        self._filter_row = QHBoxLayout()
        self._filter_row.setSpacing(6)
        tb_lay.addLayout(self._filter_row)
        root.addWidget(top_bar)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        root.addWidget(scroll, stretch=1)

        self._host = QWidget()
        self._layout = QVBoxLayout(self._host)
        self._layout.setContentsMargins(16, 16, 16, 16)
        self._layout.setSpacing(14)
        self._layout.addStretch()
        scroll.setWidget(self._host)

    def set_account(self, account: Optional[AccountStats]) -> None:
        self._account = account
        saved_filter = str(self._settings.get("career_active_filter", "ALL")) if self._settings else "ALL"
        if account is not None:
            valid = {"ALL", "Pilot Ranks"} | set(account.grouped_career_cards().keys())
            self._active_filter = saved_filter if saved_filter in valid else "ALL"
        else:
            self._active_filter = "ALL"
        self._rebuild_filter_pills()
        self._render_sections()

    def _rebuild_filter_pills(self) -> None:
        while self._filter_row.count():
            item = self._filter_row.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        self._filter_buttons.clear()

        if self._account is None:
            return

        groups = self._account.grouped_career_cards()
        keys = ["ALL", "Pilot Ranks"] + list(groups.keys())
        for key in keys:
            short = self._short_pill_label(key)
            btn = QPushButton(short)
            btn.setCheckable(True)
            btn.setToolTip(key)
            btn.clicked.connect(lambda _checked=False, k=key: self._select_filter(k))
            self._filter_row.addWidget(btn)
            self._filter_buttons[key] = btn
        self._sync_filter_styles()

    @staticmethod
    def _short_pill_label(title: str) -> str:
        if title == "ALL":
            return "All"
        if title == "Pilot Ranks":
            return "Ranks"
        low = title.lower()
        if "deathmatch" in low:
            return "TDM"
        if "air superiority" in low:
            return "AS"
        if "priority target" in low:
            return "PT"
        if "elimination" in low:
            return "ELIM"
        if "combat" in low:
            return "Combat"
        if "hangar" in low:
            return "Hangar"
        if "pilot" in low:
            return "Pilot"
        if "additional" in low:
            return "More"
        return title[:14]

    def _select_filter(self, key: str) -> None:
        self._active_filter = key
        if self._settings:
            self._settings.set("career_active_filter", key)
        self._sync_filter_styles()
        self._render_sections()

    def _sync_filter_styles(self) -> None:
        for k, btn in self._filter_buttons.items():
            active = k == self._active_filter
            btn.setChecked(active)
            btn.setObjectName("PrimaryButton" if active else "")
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def _render_sections(self) -> None:
        while self._layout.count():
            item = self._layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

        if self._account is None:
            empty = QLabel("Sign in and refresh to view your career telemetry cards.")
            empty.setStyleSheet("color: #7f99b0; padding: 20px;")
            self._layout.addWidget(empty)
            self._layout.addStretch()
            return

        # Pilot Ranks & Levels progression at the top (shown in ALL, Pilot Ranks, or Hangar & Progression filter)
        if self._active_filter in ("ALL", "Pilot Ranks", "Hangar & Progression"):
            progress = compute_pilot_rank_progress(self._account.xp, self._account.pilot_level)
            self._layout.addWidget(self._build_pilot_ranks_section(progress))

        groups = self._account.grouped_career_cards()
        for group_title, entries in groups.items():
            if self._active_filter != "ALL" and group_title != self._active_filter:
                continue
            self._layout.addWidget(self._build_group_section(group_title, entries))

        # Hangar Unlock Roadmap (shown in ALL or Hangar filter)
        if self._active_filter in ("ALL", "Hangar & Progression"):
            owned_ids = set(self._account.owned_by_family.keys())
            all_planes = get_all_aircraft()
            locked_planes = [p for p in all_planes if p.family_id not in owned_ids]

            if locked_planes:
                inferred_hl = self._account.hangar_level
                if inferred_hl is None and self._account.aircraft:
                    inferred_hl = max(a.info.hangar_level for a in self._account.aircraft)

                if inferred_hl is not None:
                    available_now = [p for p in locked_planes if p.hangar_level <= inferred_hl]
                    next_tiers = [p for p in locked_planes if p.hangar_level > inferred_hl]
                    next_hl = min((p.hangar_level for p in next_tiers), default=None)
                    next_unlocks = [p for p in next_tiers if p.hangar_level == next_hl] if next_hl else []

                    roadmap = self._build_unlock_roadmap(
                        inferred_hl,
                        is_exact=(self._account.hangar_level is not None),
                        hangar_points=self._account.hangar_points,
                        available_now=available_now,
                        next_hl=next_hl,
                        next_unlocks=next_unlocks,
                    )
                    self._layout.addWidget(roadmap)

        self._layout.addStretch()

    def _build_group_section(self, title: str, entries: List[Tuple[str, str]]) -> QFrame:
        icon_kind, accent = icon_kind_for_section(title)
        card = HudCornerFrame(accent=accent)
        card.setObjectName("SectionGroupCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 16)
        layout.setSpacing(12)

        hdr_row = QHBoxLayout()
        hdr_row.setSpacing(10)
        hdr_row.addWidget(HudIcon(icon_kind, color=accent, size=28, with_box=True))

        hdr = QLabel(title.upper())
        hdr.setObjectName("SectionHeader")
        hdr.setStyleSheet(
            f"font-family: 'Segoe UI', Arial, sans-serif; font-size: 13px; font-weight: 700;"
            f"color: {accent}; letter-spacing: 1.2px;"
        )
        hdr_row.addWidget(hdr)
        hdr_row.addStretch()

        count_chip = QLabel(f"{len(entries)} METRICS")
        count_chip.setObjectName("Chip")
        hdr_row.addWidget(count_chip)
        layout.addLayout(hdr_row)

        grid = QGridLayout()
        grid.setSpacing(10)
        cols = 4
        for idx, (label, value) in enumerate(entries):
            grid.addWidget(_StatTile(label, value), idx // cols, idx % cols)

        layout.addLayout(grid)
        return card

    def _build_pilot_ranks_section(self, progress: PilotRankProgress) -> QFrame:
        card = HudCornerFrame(accent="#22d3ee")
        card.setObjectName("SectionGroupCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 16)
        layout.setSpacing(12)

        # Header row
        hdr_row = QHBoxLayout()
        hdr_row.setSpacing(10)
        hdr_row.addWidget(HudIcon("star", color="#f5c542", size=28, with_box=True))

        hdr = QLabel("PILOT RANKS & LEVELS")
        hdr.setObjectName("SectionHeader")
        hdr.setStyleSheet(
            "font-family: 'Segoe UI', Arial, sans-serif; font-size: 13px; font-weight: 700;"
            "color: #22d3ee; letter-spacing: 1.2px;"
        )
        hdr_row.addWidget(hdr)
        hdr_row.addStretch()

        rank_chip = QLabel(progress.rank.name.upper())
        rank_chip.setObjectName("ChipGold")
        hdr_row.addWidget(rank_chip)

        if progress.level is not None:
            lvl_prefix = "~LV." if progress.level_is_estimated else "LV."
            lvl_chip = QLabel(f"{lvl_prefix} {progress.level}")
            lvl_chip.setObjectName("ChipAccent")
            hdr_row.addWidget(lvl_chip)

        if progress.xp is not None:
            xp_chip = QLabel(f"{progress.xp:,} XP")
            xp_chip.setObjectName("Chip")
            hdr_row.addWidget(xp_chip)

        layout.addLayout(hdr_row)

        # Current Rank XP Progress Panel
        prog_box = QFrame()
        prog_box.setObjectName("SpecCell")
        pb_lay = QVBoxLayout(prog_box)
        pb_lay.setContentsMargins(14, 11, 14, 11)
        pb_lay.setSpacing(8)

        top_meta = QHBoxLayout()
        top_meta.setSpacing(8)
        cur_lbl = QLabel(
            f"RANK {progress.rank.index + 1} / {len(PILOT_RANKS)}  •  "
            f"{progress.rank.name.upper()} ({progress.rank.level_range_label})"
        )
        cur_lbl.setStyleSheet("font-size: 13px; font-weight: 700; color: #f4f8fc;")
        top_meta.addWidget(cur_lbl)
        top_meta.addStretch()

        if progress.next_rank is not None:
            if progress.xp is not None:
                next_txt = (
                    f"NEXT: {progress.next_rank.name.upper()} (Lv.{progress.next_rank.min_level})  •  "
                    f"{progress.xp_remaining_to_next:,} XP TO GO"
                )
            else:
                next_txt = f"NEXT: {progress.next_rank.name.upper()} (Lv.{progress.next_rank.min_level})"
            next_col = "#6ee2ff"
        else:
            next_txt = "MAXIMUM PILOT RANK ACHIEVED  •  AIR MARSHAL"
            next_col = "#fcd34d"
        next_lbl = QLabel(next_txt)
        next_lbl.setStyleSheet(f"font-size: 12px; font-weight: 700; color: {next_col};")
        top_meta.addWidget(next_lbl)
        pb_lay.addLayout(top_meta)

        xp_bar = QProgressBar()
        xp_bar.setRange(0, 1000)
        xp_bar.setValue(int(round(progress.rank_progress_pct * 10)))
        xp_bar.setFixedHeight(22)
        if progress.next_rank is None:
            xp_bar.setFormat(
                f"MAX RANK  •  {progress.xp:,} XP" if progress.xp is not None else "MAX RANK  •  AIR MARSHAL"
            )
        elif progress.xp is not None:
            xp_bar.setFormat(
                f"{progress.xp_into_rank:,} / {progress.xp_for_next_rank:,} XP  ({progress.rank_progress_pct:.1f}%)"
            )
        else:
            xp_bar.setFormat(f"{progress.rank_progress_pct:.0f}% through {progress.rank.name}")
        pb_lay.addWidget(xp_bar)

        # Secondary line: overall road to Air Marshal (Lv.200)
        am_row = QHBoxLayout()
        am_row.setSpacing(8)
        if progress.xp is not None:
            am_left = QLabel(
                f"ROAD TO AIR MARSHAL (LV.200):  {progress.xp:,} / {TOTAL_XP_TO_AIR_MARSHAL:,} XP  "
                f"({progress.air_marshal_progress_pct:.1f}%)"
            )
            am_right_txt = (
                f"{progress.xp_remaining_to_air_marshal:,} XP remaining"
                if progress.xp_remaining_to_air_marshal > 0
                else "Lv.200+ Air Marshal Unlocked"
            )
        else:
            am_left = QLabel(f"ROAD TO AIR MARSHAL (LV.200):  {TOTAL_XP_TO_AIR_MARSHAL:,} TOTAL XP")
            am_right_txt = (
                f"~{progress.xp_remaining_to_air_marshal:,} XP from rank start"
                if progress.xp_remaining_to_air_marshal > 0
                else "Lv.200+ Air Marshal Unlocked"
            )
        am_left.setStyleSheet("font-size: 11.5px; font-weight: 600; color: #9fb3c8;")
        am_right = QLabel(am_right_txt)
        am_right.setStyleSheet("font-size: 11.5px; font-weight: 600; color: #f5c542;")
        am_row.addWidget(am_left)
        am_row.addStretch()
        am_row.addWidget(am_right)
        pb_lay.addLayout(am_row)

        layout.addWidget(prog_box)

        # All 21 Pilot Ranks grid (3 columns x 7 rows)
        grid = QGridLayout()
        grid.setSpacing(8)
        cols = 3
        for idx, rank in enumerate(PILOT_RANKS):
            if rank.index < progress.rank.index:
                state = "completed"
            elif rank.index == progress.rank.index:
                state = "current"
            else:
                state = "locked"
            grid.addWidget(_PilotRankTile(rank, state=state), idx // cols, idx % cols)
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
        card = HudCornerFrame(accent="#f5c542")
        card.setObjectName("SectionGroupCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 16)
        layout.setSpacing(10)

        hl_tag = f"HANGAR LEVEL {current_hl}" if is_exact else f"ESTIMATED HANGAR LEVEL {current_hl}+"
        hp_note = f"  •  {hangar_points:,} Hangar Points" if hangar_points is not None else ""

        hdr_row = QHBoxLayout()
        hdr_row.setSpacing(10)
        hdr_row.addWidget(HudIcon("hangar", color="#f5c542", size=28, with_box=True))
        hdr = QLabel(f"AIRCRAFT UNLOCK ROADMAP  —  {hl_tag}{hp_note}")
        hdr.setObjectName("SectionHeader")
        hdr.setStyleSheet(
            "font-family: 'Segoe UI', Arial, sans-serif; font-size: 13px; font-weight: 700;"
            "color: #f5c542; letter-spacing: 1.2px;"
        )
        hdr_row.addWidget(hdr)
        hdr_row.addStretch()
        layout.addLayout(hdr_row)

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
