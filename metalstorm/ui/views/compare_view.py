"""Side-by-side Aircraft Compare tab with Level 1-20 upgrade sliders and 5-axis Telemetry Radar Chart."""

from __future__ import annotations

from typing import Callable, Dict, List, Optional

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from metalstorm.core.catalog import AircraftInfo, get_all_aircraft, scaled_stat
from metalstorm.core.models import AccountStats
from metalstorm.ui.widgets.aircraft_art import AircraftArtFrame
from metalstorm.ui.widgets.charts import RadarCompareChart
from metalstorm.ui.widgets.hud_icons import HudCornerFrame, HudIcon


def _normalize_plane_radar(info: AircraftInfo, level: int = 1) -> List[float]:
    """Normalize [Scaled HP, Top Speed AB, Agility, Accel AB, Turn Rate] into [0.05..1.0]."""
    s = info.stats or {}
    base_hp = float(s.get("health") or 100)
    hp_scaled = float(scaled_stat(base_hp, level))
    # Max unmodded Lv.20 HP across all planes is ~420 (A-6 Intruder 210 * 2)
    hp = hp_scaled / 420.0
    spd = float(s.get("topSpeedAfterburner") or s.get("topSpeed") or 1000) / 1600.0
    agil = float((info.ratings or {}).get("agility") or 3) / 5.0
    accel = float(s.get("accelerationAfterburner") or s.get("acceleration") or 40) / 65.0
    turn = float(s.get("turnRate") or 35) / 42.0
    return [hp, spd, agil, accel, turn]


class _ComparePlaneColumn(HudCornerFrame):
    level_changed = pyqtSignal(int)

    def __init__(self, accent: str, initial_level: int = 1, parent: Optional[QWidget] = None) -> None:
        super().__init__(accent=accent, parent=parent)
        self._accent_hex = accent
        self._info: Optional[AircraftInfo] = None
        self._owned_level: Optional[int] = None
        self.setObjectName("SectionGroupCard")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        self.art = AircraftArtFrame()
        self.art.setFixedHeight(165)
        layout.addWidget(self.art)

        self.name_lbl = QLabel("—")
        self.name_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.name_lbl.setStyleSheet(f"font-size: 18px; font-weight: 700; color: {accent}; letter-spacing: 1px;")
        layout.addWidget(self.name_lbl)

        self.role_lbl = QLabel("—")
        self.role_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.role_lbl.setStyleSheet("font-size: 12px; font-weight: 700; color: #f5c542; letter-spacing: 1px;")
        layout.addWidget(self.role_lbl)

        self.traits_lbl = QLabel("")
        self.traits_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.traits_lbl.setWordWrap(True)
        self.traits_lbl.setStyleSheet("font-size: 11.5px; color: #a8c5da;")
        layout.addWidget(self.traits_lbl)

        # ---- Upgrade Level Slider Panel (Lv.1 -> Lv.20) ----
        lvl_box = QFrame()
        lvl_box.setObjectName("SpecCell")
        lb_lay = QVBoxLayout(lvl_box)
        lb_lay.setContentsMargins(12, 10, 12, 10)
        lb_lay.setSpacing(8)

        top_lvl = QHBoxLayout()
        top_lvl.setSpacing(8)
        self.sys_lvl_lbl = QLabel(f"SYS LEVEL {initial_level}")
        self.sys_lvl_lbl.setStyleSheet(f"font-size: 13px; font-weight: 700; color: {accent}; letter-spacing: 0.8px;")
        top_lvl.addWidget(self.sys_lvl_lbl)
        top_lvl.addStretch()

        self.hp_live_lbl = QLabel("HP: —")
        self.hp_live_lbl.setStyleSheet("font-size: 13.5px; font-weight: 700; color: #22c55e;")
        top_lvl.addWidget(self.hp_live_lbl)
        lb_lay.addLayout(top_lvl)

        btn_lvl = QHBoxLayout()
        btn_lvl.setSpacing(8)
        self.my_lvl_btn = QPushButton("MY LVL")
        self.my_lvl_btn.setVisible(False)
        self.my_lvl_btn.setFixedHeight(26)
        self.my_lvl_btn.setStyleSheet("padding: 2px 10px; font-size: 11px;")
        self.my_lvl_btn.clicked.connect(self._set_my_level)
        btn_lvl.addWidget(self.my_lvl_btn)

        self.max_btn = QPushButton("⚡ MAX OUT")
        self.max_btn.setFixedHeight(26)
        self.max_btn.setMinimumWidth(96)
        self.max_btn.setStyleSheet(
            "padding: 2px 10px; font-size: 11px; color: #fcd34d;"
            "background-color: #241c09; border: 1px solid #634d16; border-radius: 4px;"
        )
        self.max_btn.clicked.connect(self._toggle_max_level)
        btn_lvl.addWidget(self.max_btn)
        btn_lvl.addStretch()
        lb_lay.addLayout(btn_lvl)

        self.level_slider = QSlider(Qt.Orientation.Horizontal)
        self.level_slider.setRange(1, 20)
        self.level_slider.setValue(max(1, min(20, int(initial_level))))
        self.level_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.level_slider.setTickInterval(1)
        self.level_slider.setStyleSheet(
            f"""
            QSlider::groove:horizontal {{
                height: 6px;
                background: #132230;
                border-radius: 3px;
            }}
            QSlider::sub-page:horizontal {{
                background: {accent};
                border-radius: 3px;
            }}
            QSlider::handle:horizontal {{
                background: #070a0f;
                border: 2px solid {accent};
                width: 14px;
                height: 14px;
                margin: -5px 0;
                border-radius: 4px;
            }}
            """
        )
        self.level_slider.valueChanged.connect(self._on_slider_changed)
        lb_lay.addWidget(self.level_slider)

        # Milestone strip: L1 / S8 / P12 / M16 / M20
        ms_row = QHBoxLayout()
        self._milestone_labels: Dict[int, QLabel] = {}
        for req_lvl, tag in ((1, "L1"), (8, "S8"), (12, "P12"), (16, "M16"), (20, "M20")):
            lbl = QLabel(tag)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            ms_row.addWidget(lbl)
            self._milestone_labels[req_lvl] = lbl
        lb_lay.addLayout(ms_row)
        layout.addWidget(lvl_box)

        # Flight & scaled combat specs
        self.specs_grid = QGridLayout()
        self.specs_grid.setSpacing(6)
        layout.addLayout(self.specs_grid)

        # Scaled Weapons section
        self.weapons_host = QWidget()
        self.weapons_layout = QVBoxLayout(self.weapons_host)
        self.weapons_layout.setContentsMargins(0, 2, 0, 0)
        self.weapons_layout.setSpacing(5)
        layout.addWidget(self.weapons_host)

        layout.addStretch()

    @property
    def current_level(self) -> int:
        return int(self.level_slider.value())

    def set_level(self, level: int) -> None:
        self.level_slider.setValue(max(1, min(20, int(level))))

    def _toggle_max_level(self) -> None:
        self.level_slider.setValue(1 if self.current_level == 20 else 20)

    def _set_my_level(self) -> None:
        if self._owned_level is not None:
            self.level_slider.setValue(max(1, min(20, self._owned_level)))

    def _on_slider_changed(self, level: int) -> None:
        self._refresh_scaled_ui()
        self.level_changed.emit(level)

    def set_plane(self, info: AircraftInfo, owned_level: Optional[int] = None) -> None:
        self._info = info
        self._owned_level = owned_level
        self.art.set_aircraft(
            info.image_path,
            info.full_name,
            badge_text="UPCOMING" if info.upcoming else "",
        )
        self.name_lbl.setText(info.full_name.upper())
        own_txt = f"  •  OWNED LV.{owned_level}" if owned_level is not None else f"  •  HANGAR LV.{info.hangar_level}"
        self.role_lbl.setText(f"{info.role.upper()}{own_txt}")
        self.traits_lbl.setText("  •  ".join(t.upper() for t in info.traits) if info.traits else "STANDARD AIRFRAME")

        self.my_lvl_btn.setVisible(owned_level is not None)
        if owned_level is not None:
            self.my_lvl_btn.setText(f"MY LV.{owned_level}")

        self._refresh_scaled_ui()

    def _refresh_scaled_ui(self) -> None:
        lvl = self.current_level
        self.sys_lvl_lbl.setText(f"SYS LEVEL {lvl}")
        self.max_btn.setText("↺ LVL 1" if lvl == 20 else "⚡ MAX OUT")

        for req_lvl, lbl in self._milestone_labels.items():
            unlocked = lvl >= req_lvl
            color = self._accent_hex if unlocked else "#5b7187"
            lbl.setStyleSheet(f"font-size: 10.5px; font-weight: 700; color: {color};")

        if self._info is None:
            return

        s = self._info.stats or {}
        base_hp = float(s.get("health") or 0)
        hp_now = scaled_stat(base_hp, lvl) if base_hp else 0
        self.hp_live_lbl.setText(f"HP: {hp_now:,}" if hp_now else "HP: —")

        while self.specs_grid.count():
            item = self.specs_grid.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

        na = "TBD" if self._info.upcoming else "—"

        def _fmt(val, suffix: str = "") -> str:
            return f"{val}{suffix}" if val is not None else na

        rows = [
            (f"HEALTH (LV.{lvl})", f"{hp_now:,} HP" if hp_now else na, "#22c55e"),
            ("AFTERBURNER", _fmt(s.get("topSpeedAfterburner"), " km/h"), "#38e8ff"),
            ("TURN RATE", _fmt(s.get("turnRate"), " °/s"), "#f4f8fc"),
            ("RADAR", _fmt(s.get("radarRange"), " km"), "#f4f8fc"),
            ("CLIMB", _fmt(s.get("climbSpeed"), " m/s"), "#f4f8fc"),
            ("ROLL RATE", _fmt(s.get("rollRate"), " °/s"), "#f4f8fc"),
            ("FLARES", _fmt(s.get("flareCount")), "#f4f8fc"),
            ("DIFFICULTY", f"{self._info.difficulty} / 5", "#f5c542"),
        ]
        for idx, (k, v, col) in enumerate(rows):
            cell = QFrame()
            cell.setObjectName("SpecCell")
            cl = QVBoxLayout(cell)
            cl.setContentsMargins(9, 6, 9, 6)
            cl.setSpacing(2)
            kl = QLabel(k)
            kl.setStyleSheet("font-size: 10px; font-weight: 700; color: #8aa3b8;")
            vl = QLabel(v)
            vl.setStyleSheet(f"font-size: 13.5px; font-weight: 700; color: {col};")
            cl.addWidget(kl)
            cl.addWidget(vl)
            self.specs_grid.addWidget(cell, idx // 2, idx % 2)

        # Render scaled weapons
        while self.weapons_layout.count():
            item = self.weapons_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

        weapons = self._info.weapons or {}
        lines: List[str] = []
        for c in weapons.get("cannons") or []:
            base_dps = c.get("maxDamage")
            dps_txt = f"{scaled_stat(base_dps, lvl):,} DPS" if base_dps is not None else na
            rng_txt = f"{c['idealRange']} km" if c.get("idealRange") is not None else na
            lines.append(f"CANNON  •  {c.get('type', '')}  •  {dps_txt}  •  {rng_txt}")
        for m in weapons.get("missiles") or []:
            base_dmg = m.get("damage")
            dmg_txt = f"{scaled_stat(base_dmg, lvl):,} dmg" if base_dmg is not None else "—"
            rng = f"  •  {m.get('rangeValue')} km" if m.get("rangeValue") is not None else ""
            lines.append(f"MISSILE  •  {m.get('quantity', '')}× {m.get('guidance', '')}  •  {dmg_txt}{rng}")
        for r in weapons.get("rockets") or []:
            base_dmg = r.get("damage")
            dmg_txt = f"{scaled_stat(base_dmg, lvl):,} dmg" if base_dmg is not None else "—"
            lines.append(f"ROCKET  •  {r.get('quantity', '')}× {r.get('type', '')}  •  {dmg_txt}")

        if lines:
            wh = QLabel(f"SCALED ARMAMENT (LV.{lvl})")
            wh.setObjectName("KpiTitle")
            self.weapons_layout.addWidget(wh)
            for line in lines:
                wl = QLabel(line)
                wl.setWordWrap(True)
                wl.setStyleSheet(
                    "font-size: 11.5px; color: #dce9f5; background-color: #080e16;"
                    "border: 1px solid #172331; border-radius: 5px; padding: 5px 8px;"
                )
                self.weapons_layout.addWidget(wl)


class CompareView(QWidget):
    """Compare any two Metalstorm aircraft side-by-side with Lv.1-20 upgrade sliders and 5-axis Radar."""

    def __init__(
        self,
        initial_plane_a: Optional[str] = None,
        initial_plane_b: Optional[str] = None,
        initial_level_a: int = 1,
        initial_level_b: int = 1,
        on_selection_changed: Optional[Callable[[str, str], None]] = None,
        on_levels_changed: Optional[Callable[[int, int], None]] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._planes: List[AircraftInfo] = get_all_aircraft()
        self._by_id: Dict[str, AircraftInfo] = {p.family_id: p for p in self._planes}
        self._account: Optional[AccountStats] = None
        self._on_selection_changed = on_selection_changed
        self._on_levels_changed = on_levels_changed
        self._initializing = True

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(12)

        # Selection Matrix Bar
        bar = QHBoxLayout()
        bar.setSpacing(10)
        bar.addWidget(HudIcon("crosshair", color="#22d3ee", size=26, with_box=True))
        title = QLabel(">_ AIRCRAFT COMPARISON MATRIX")
        title.setObjectName("SectionHeader")
        bar.addWidget(title)
        bar.addStretch()

        lbl_a = QLabel("JET A:")
        lbl_a.setStyleSheet("font-weight: 700; color: #22d3ee;")
        bar.addWidget(lbl_a)

        self.combo_a = QComboBox()
        self.combo_a.setMinimumWidth(200)
        for p in self._planes:
            self.combo_a.addItem(f"{p.full_name} (HL {p.hangar_level})", p.family_id)
        self.combo_a.currentIndexChanged.connect(self._render_comparison)
        bar.addWidget(self.combo_a)

        swap_btn = QPushButton("⇄ Swap")
        swap_btn.clicked.connect(self._swap)
        bar.addWidget(swap_btn)

        lbl_b = QLabel("JET B:")
        lbl_b.setStyleSheet("font-weight: 700; color: #f43f8e;")
        bar.addWidget(lbl_b)

        self.combo_b = QComboBox()
        self.combo_b.setMinimumWidth(200)
        for p in self._planes:
            self.combo_b.addItem(f"{p.full_name} (HL {p.hangar_level})", p.family_id)
        self.combo_b.currentIndexChanged.connect(self._render_comparison)
        bar.addWidget(self.combo_b)
        root.addLayout(bar)

        # Main 3-column comparison area inside scroll
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        host = QWidget()
        cols = QHBoxLayout(host)
        cols.setContentsMargins(0, 0, 0, 0)
        cols.setSpacing(12)

        self.col_a = _ComparePlaneColumn("#22d3ee", initial_level=initial_level_a)
        self.col_b = _ComparePlaneColumn("#f43f8e", initial_level=initial_level_b)
        self.col_a.level_changed.connect(self._on_level_changed)
        self.col_b.level_changed.connect(self._on_level_changed)

        radar_card = HudCornerFrame(accent="#22d3ee")
        radar_card.setObjectName("SectionGroupCard")
        rc_lay = QVBoxLayout(radar_card)
        rc_lay.setContentsMargins(14, 14, 14, 14)
        rc_lay.setSpacing(10)

        rh = QLabel("TELEMETRY RADAR")
        rh.setObjectName("SectionHeader")
        rc_lay.addWidget(rh)

        self.radar_chart = RadarCompareChart()
        rc_lay.addWidget(self.radar_chart, stretch=1)

        self.legend_a = QLabel("■ Plane A")
        self.legend_a.setStyleSheet(
            "font-size: 12.5px; font-weight: 700; color: #22d3ee;"
            "background-color: #091520; border: 1px solid #183d4d; border-radius: 5px; padding: 6px 10px;"
        )
        rc_lay.addWidget(self.legend_a)

        self.legend_b = QLabel("■ Plane B")
        self.legend_b.setStyleSheet(
            "font-size: 12.5px; font-weight: 700; color: #f43f8e;"
            "background-color: #1c0c16; border: 1px solid #591c3b; border-radius: 5px; padding: 6px 10px;"
        )
        rc_lay.addWidget(self.legend_b)

        cols.addWidget(self.col_a, stretch=1)
        cols.addWidget(self.col_b, stretch=1)
        cols.addWidget(radar_card, stretch=1)
        scroll.setWidget(host)
        root.addWidget(scroll, stretch=1)

        # Restore saved pair or default to F-22 Raptor vs Su-57 Felon
        target_a = initial_plane_a or "family:f22a"
        target_b = initial_plane_b or "family:su57"
        idx_a = self.combo_a.findData(target_a)
        idx_b = self.combo_b.findData(target_b)
        if idx_a >= 0:
            self.combo_a.setCurrentIndex(idx_a)
        if idx_b >= 0:
            self.combo_b.setCurrentIndex(idx_b)
        elif len(self._planes) > 1:
            self.combo_b.setCurrentIndex(1)
        self._initializing = False
        self._render_comparison()

    def set_account(self, account: Optional[AccountStats]) -> None:
        self._account = account
        self._render_comparison()

    def _swap(self) -> None:
        a_idx, b_idx = self.combo_a.currentIndex(), self.combo_b.currentIndex()
        a_lvl, b_lvl = self.col_a.current_level, self.col_b.current_level
        self.combo_a.blockSignals(True)
        self.combo_b.blockSignals(True)
        self.col_a.level_slider.blockSignals(True)
        self.col_b.level_slider.blockSignals(True)
        try:
            self.combo_a.setCurrentIndex(b_idx)
            self.combo_b.setCurrentIndex(a_idx)
            self.col_a.set_level(b_lvl)
            self.col_b.set_level(a_lvl)
        finally:
            self.combo_a.blockSignals(False)
            self.combo_b.blockSignals(False)
            self.col_a.level_slider.blockSignals(False)
            self.col_b.level_slider.blockSignals(False)
        self._render_comparison()
        if not self._initializing and self._on_levels_changed:
            self._on_levels_changed(self.col_a.current_level, self.col_b.current_level)

    def _on_level_changed(self, _level: int) -> None:
        self._update_radar_and_legend()
        if not self._initializing and self._on_levels_changed:
            self._on_levels_changed(self.col_a.current_level, self.col_b.current_level)

    def _render_comparison(self) -> None:
        fid_a = self.combo_a.currentData()
        fid_b = self.combo_b.currentData()
        if not fid_a or not fid_b:
            return
        pa = self._by_id.get(fid_a)
        pb = self._by_id.get(fid_b)
        if not pa or not pb:
            return

        owned_map = self._account.owned_by_family if self._account else {}
        lvl_a = owned_map[fid_a].plane_level if fid_a in owned_map else None
        lvl_b = owned_map[fid_b].plane_level if fid_b in owned_map else None

        self.col_a.set_plane(pa, lvl_a)
        self.col_b.set_plane(pb, lvl_b)
        self._update_radar_and_legend()

        if not self._initializing and self._on_selection_changed:
            self._on_selection_changed(fid_a, fid_b)

    def _update_radar_and_legend(self) -> None:
        fid_a = self.combo_a.currentData()
        fid_b = self.combo_b.currentData()
        pa = self._by_id.get(fid_a) if fid_a else None
        pb = self._by_id.get(fid_b) if fid_b else None
        if not pa or not pb:
            return
        lvl_a = self.col_a.current_level
        lvl_b = self.col_b.current_level
        self.radar_chart.set_comparison(
            pa.full_name,
            _normalize_plane_radar(pa, lvl_a),
            pb.full_name,
            _normalize_plane_radar(pb, lvl_b),
        )
        self.legend_a.setText(f"■  {pa.full_name.upper()}  [LV.{lvl_a}]")
        self.legend_b.setText(f"■  {pb.full_name.upper()}  [LV.{lvl_b}]")
