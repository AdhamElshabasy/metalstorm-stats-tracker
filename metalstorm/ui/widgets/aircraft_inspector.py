"""Futuristic right-side Aircraft Inspector panel with high-res art, live stats, specs, and weapons."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from metalstorm.core.catalog import AircraftInfo
from metalstorm.core.models import AircraftStat
from metalstorm.ui.widgets.aircraft_art import AircraftArtFrame, FormPipsWidget


class _SpecCell(QFrame):
    def __init__(self, label: str, value: str, accent: Optional[str] = None, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("SpecCell")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 7, 10, 7)
        layout.setSpacing(2)

        lbl = QLabel(label)
        lbl.setStyleSheet(
            "font-family: 'Segoe UI', Arial, sans-serif; font-size: 11px; font-weight: 700;"
            "color: #9fb3c8; letter-spacing: 0.5px; text-transform: uppercase;"
        )
        layout.addWidget(lbl)

        val = QLabel(value)
        color = accent or "#f4f8fc"
        val.setStyleSheet(
            f"font-family: 'Segoe UI', Arial, sans-serif; font-size: 14.5px; font-weight: 700; color: {color};"
        )
        layout.addWidget(val)


class AircraftInspectorPanel(QFrame):
    """Displays high-res aircraft art, pilot progress (if owned), flight specs, and weapons."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("InspectorPanel")
        self.setMinimumWidth(380)
        self.setMaximumWidth(560)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        outer.addWidget(scroll)

        self._container = QWidget()
        self._layout = QVBoxLayout(self._container)
        self._layout.setContentsMargins(16, 16, 16, 16)
        self._layout.setSpacing(12)
        scroll.setWidget(self._container)

        # Header
        self._title_lbl = QLabel("SELECT AN AIRCRAFT")
        self._title_lbl.setStyleSheet("font-size: 20px; font-weight: 700; color: #e9f2fb;")
        self._layout.addWidget(self._title_lbl)

        chip_row = QHBoxLayout()
        chip_row.setSpacing(6)
        self._role_chip = QLabel("—")
        self._role_chip.setObjectName("Chip")
        chip_row.addWidget(self._role_chip)

        self._hangar_chip = QLabel("HL —")
        self._hangar_chip.setObjectName("ChipAccent")
        chip_row.addWidget(self._hangar_chip)

        self._status_chip = QLabel("LOCKED")
        self._status_chip.setObjectName("ChipLocked")
        chip_row.addWidget(self._status_chip)
        chip_row.addStretch()
        self._layout.addLayout(chip_row)

        # High-res HUD art frame
        self._art = AircraftArtFrame()
        self._art.setFixedHeight(200)
        self._layout.addWidget(self._art)

        # Dynamic sections container
        self._details_widget = QWidget()
        self._details_layout = QVBoxLayout(self._details_widget)
        self._details_layout.setContentsMargins(0, 0, 0, 0)
        self._details_layout.setSpacing(10)
        self._layout.addWidget(self._details_widget)
        self._layout.addStretch()

    def show_aircraft(self, info: AircraftInfo, owned: Optional[AircraftStat] = None) -> None:
        self._title_lbl.setText(info.full_name)
        self._role_chip.setText(info.role.upper())
        self._hangar_chip.setText(f"HANGAR LV.{info.hangar_level}")

        if owned is not None:
            self._status_chip.setText(f"OWNED  •  LV.{owned.plane_level}")
            self._status_chip.setObjectName("ChipOwned")
        elif info.upcoming:
            self._status_chip.setText("UPCOMING")
            self._status_chip.setObjectName("ChipUpcoming")
        else:
            self._status_chip.setText("LOCKED")
            self._status_chip.setObjectName("ChipLocked")
        self._status_chip.style().unpolish(self._status_chip)
        self._status_chip.style().polish(self._status_chip)

        self._art.set_aircraft(
            info.image_path,
            info.full_name,
            badge_text="UPCOMING" if info.upcoming else "",
        )

        # Clear previous dynamic details
        while self._details_layout.count():
            item = self._details_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

        # 0. Upcoming release banner (if upcoming)
        if info.upcoming:
            note_txt = f"UPCOMING AIRCRAFT  •  {info.release_note}" if info.release_note else "UPCOMING AIRCRAFT"
            banner = QLabel(f"{note_txt}\nUnconfirmed stats are marked TBD until release.")
            banner.setWordWrap(True)
            banner.setStyleSheet(
                "font-family: 'Segoe UI', Arial, sans-serif; font-size: 12px; font-weight: 600;"
                "color: #fcd34d; background-color: #261a06; border: 1px solid #b45309;"
                "border-radius: 6px; padding: 8px 10px;"
            )
            self._details_layout.addWidget(banner)

        # 1. Pilot Live Stats (if owned)
        if owned is not None:
            self._add_section_header("PILOT SERVICE RECORD")
            grid = QGridLayout()
            grid.setSpacing(6)
            recent_wr = owned.recent_win_rate_pct
            recent_str = f"{recent_wr:.0f}%" if recent_wr is not None else "—"
            pilot_cells = [
                ("Trophies", f"{owned.trophy_count:,}", "#f0b429"),
                ("Peak Trophies", f"{owned.highest_trophy_count:,}", "#e9f2fb"),
                ("Matches", f"{owned.matches_played:,}", "#e9f2fb"),
                ("Win Rate", f"{owned.win_rate_pct:.1f}%", "#4ade80" if owned.win_rate_pct >= 50 else "#e9f2fb"),
                ("Last 20 WR", recent_str, "#5ad9ff"),
                ("Last Flown", owned.last_flown_str, "#94a7bd"),
            ]
            for idx, (k, v, c) in enumerate(pilot_cells):
                grid.addWidget(_SpecCell(k, v, c), idx // 3, idx % 3)
            wrap = QWidget()
            wrap.setLayout(grid)
            self._details_layout.addWidget(wrap)

            # Recent 20-match form pips
            form_lbl = QLabel("RECENT FORM (LAST 20)")
            form_lbl.setObjectName("KpiTitle")
            self._details_layout.addWidget(form_lbl)
            pips = FormPipsWidget(owned.recent_games_won)
            self._details_layout.addWidget(pips)

            if owned.equipped_mods:
                mods_lbl = QLabel(f"Equipped Mods: {owned.mods_summary}")
                mods_lbl.setWordWrap(True)
                mods_lbl.setStyleSheet("font-family: 'Segoe UI', Arial, sans-serif; font-size: 12.5px; color: #b6c8db;")
                self._details_layout.addWidget(mods_lbl)

        # 2. Traits
        if info.traits:
            traits_row = QHBoxLayout()
            traits_row.setSpacing(6)
            for trait in info.traits:
                t = QLabel(trait.upper())
                t.setObjectName("TraitTag")
                traits_row.addWidget(t)
            traits_row.addStretch()
            tw = QWidget()
            tw.setLayout(traits_row)
            self._details_layout.addWidget(tw)

        # 2.5 Abilities (when available, e.g. upcoming aircraft)
        if info.abilities:
            self._add_section_header("SPECIAL & PASSIVE ABILITIES")
            for kind, ab_name in info.abilities.items():
                ab_lbl = QLabel(f"{kind.upper()}   {ab_name}")
                ab_lbl.setWordWrap(True)
                ab_lbl.setStyleSheet(
                    "font-family: 'Segoe UI', Arial, sans-serif; font-size: 12.5px; color: #e2ecf7;"
                    "background-color: #0c1520; border: 1px solid #1e2d3f; border-radius: 5px; padding: 7px 10px;"
                )
                self._details_layout.addWidget(ab_lbl)

        # 3. Flight Performance Specs
        if info.stats:
            self._add_section_header("FLIGHT TELEMETRY & SPECS")
            s = info.stats
            na = "TBD" if info.upcoming else "—"

            def _fmt(val: Any, suffix: str = "") -> str:
                return f"{val}{suffix}" if val is not None else na

            top_spd = s.get("topSpeedAfterburner") if s.get("topSpeedAfterburner") is not None else s.get("topSpeed")
            spec_items = [
                ("Health", _fmt(s.get("health"), " HP"), "#4ade80"),
                ("Top Speed", _fmt(top_spd, " km/h"), "#5ad9ff"),
                ("Turn Rate", _fmt(s.get("turnRate"), " °/s"), "#e9f2fb"),
                ("Radar Range", _fmt(s.get("radarRange"), " km"), "#5ad9ff"),
                ("Climb Speed", _fmt(s.get("climbSpeed"), " m/s"), "#e9f2fb"),
                ("Roll Rate", _fmt(s.get("rollRate"), " °/s"), "#e9f2fb"),
                ("Afterburner", _fmt(s.get("afterburnerFuel"), " s"), "#f0b429"),
                ("Flares", _fmt(s.get("flareCount")), "#e9f2fb"),
                ("Difficulty", f"{info.difficulty} / 5", "#94a7bd"),
            ]
            sgrid = QGridLayout()
            sgrid.setSpacing(6)
            for idx, (k, v, c) in enumerate(spec_items):
                sgrid.addWidget(_SpecCell(k, v, c), idx // 3, idx % 3)
            sw = QWidget()
            sw.setLayout(sgrid)
            self._details_layout.addWidget(sw)

        # 4. Weapons Loadout
        weapons = info.weapons or {}
        weapon_lines: List[str] = []
        na = "TBD" if info.upcoming else "—"
        for c in weapons.get("cannons") or []:
            dps = f"{c['maxDamage']} DPS" if c.get("maxDamage") is not None else f"{na} DPS"
            rng = f"{c['idealRange']} km" if c.get("idealRange") is not None else na
            weapon_lines.append(f"CANNON   {c.get('type', '')}  •  {dps}  •  Range {rng}")
        for m in weapons.get("missiles") or []:
            qty = m.get("quantity", "")
            dmg = f"{m['damage']} dmg" if m.get("damage") is not None else f"{na} dmg"
            rng = f"{m['rangeValue']} km" if m.get("rangeValue") is not None else (m.get("rangeType") or "")
            weapon_lines.append(
                f"MISSILE  {qty}× {m.get('guidance', '')}  •  {dmg}  •  {rng}".rstrip(" •")
            )
        for r in weapons.get("rockets") or []:
            dmg = f"{r['damage']} dmg" if r.get("damage") is not None else f"{na} dmg"
            weapon_lines.append(f"ROCKET   {r.get('quantity', '')}× {r.get('type', '')}  •  {dmg}")

        if weapon_lines:
            self._add_section_header("ARMAMENT LOADOUT")
            for line in weapon_lines:
                wl = QLabel(line)
                wl.setWordWrap(True)
                wl.setStyleSheet(
                    "font-family: 'Segoe UI', Arial, sans-serif; font-size: 12.5px; color: #e2ecf7;"
                    "background-color: #0c1520; border: 1px solid #1e2d3f; border-radius: 5px; padding: 7px 10px;"
                )
                self._details_layout.addWidget(wl)

    def _add_section_header(self, text: str) -> None:
        lbl = QLabel(text)
        lbl.setObjectName("SectionHeader")
        lbl.setStyleSheet(
            "font-family: 'Segoe UI', Arial, sans-serif; font-size: 11.5px; font-weight: 700;"
            "color: #9cd4e8; letter-spacing: 1px; margin-top: 4px;"
        )
        self._details_layout.addWidget(lbl)
