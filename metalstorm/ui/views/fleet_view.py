"""Visual Fleet tab with List/Card Grid view toggle, inline win-rate bars, and live Inspector."""

from __future__ import annotations

from typing import Callable, List, Optional

from PyQt6.QtCore import QEvent, Qt, QTimer, pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from metalstorm.core.models import AccountStats, AircraftStat
from metalstorm.core.settings import SettingsStore
from metalstorm.ui.widgets.aircraft_art import AircraftThumbnail, FormPipsWidget
from metalstorm.ui.widgets.aircraft_inspector import AircraftInspectorPanel
from metalstorm.ui.widgets.hud_icons import HudCornerFrame


def _peak_delta_label(plane: AircraftStat) -> tuple[str, str]:
    diff = plane.highest_trophy_count - plane.trophy_count
    if diff <= 0:
        return ("MAX PEAK", "#22c55e")
    return (f"▼ {diff:,}", "#94a3b8")


def _mini_wr_bar(win_rate: float) -> QProgressBar:
    bar = QProgressBar()
    bar.setRange(0, 100)
    bar.setValue(int(round(win_rate)))
    bar.setTextVisible(False)
    bar.setFixedHeight(4)
    color = "#22c55e" if win_rate >= 50 else ("#f59e0b" if win_rate > 0 else "#ef4444")
    bar.setStyleSheet(
        f"QProgressBar {{ background-color: #132230; border: none; border-radius: 2px; }}"
        f"QProgressBar::chunk {{ background-color: {color}; border-radius: 2px; }}"
    )
    return bar


class _FleetListRow(QFrame):
    """Compact horizontal tactical row (List View)."""

    clicked = pyqtSignal(str)

    def __init__(
        self,
        plane: AircraftStat,
        is_equipped: bool = False,
        selected: bool = False,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.family_id = plane.family_id
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.set_selected(selected)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 9, 14, 9)
        layout.setSpacing(12)

        layout.addWidget(AircraftThumbnail(plane.info.image_path, plane.info.name, width=74, height=44))

        # Name + Class
        name_col = QVBoxLayout()
        name_col.setSpacing(2)
        top = QHBoxLayout()
        top.setSpacing(6)
        name_lbl = QLabel(plane.info.full_name)
        name_lbl.setStyleSheet("font-size: 14.5px; font-weight: 700; color: #f4f8fc;")
        top.addWidget(name_lbl)
        if is_equipped:
            eq = QLabel("ACTIVE")
            eq.setObjectName("ChipAccent")
            top.addWidget(eq)
        top.addStretch()
        name_col.addLayout(top)

        cls_lbl = QLabel(f"CLASS: {plane.info.role.upper()}")
        cls_lbl.setStyleSheet("font-size: 11px; font-weight: 600; color: #7fa2b8; letter-spacing: 0.6px;")
        name_col.addWidget(cls_lbl)

        name_col.addWidget(FormPipsWidget(plane.recent_games_won))
        layout.addLayout(name_col, stretch=3)

        # Trophies + peak delta
        tr_col = QVBoxLayout()
        tr_col.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tr_col.setSpacing(1)
        tr_val = QLabel(f"{plane.trophy_count:,}")
        tr_val.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tr_val.setStyleSheet("font-size: 15px; font-weight: 700; color: #f5c542;")
        tr_col.addWidget(tr_val)
        delta_txt, delta_col = _peak_delta_label(plane)
        tr_sub = QLabel(delta_txt)
        tr_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tr_sub.setStyleSheet(f"font-size: 10px; font-weight: 700; color: {delta_col};")
        tr_col.addWidget(tr_sub)
        layout.addLayout(tr_col, stretch=1)

        # Matches
        m_col = QVBoxLayout()
        m_col.setAlignment(Qt.AlignmentFlag.AlignCenter)
        m_lbl = QLabel(f"{plane.matches_played:,}")
        m_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        m_lbl.setStyleSheet("font-size: 14px; font-weight: 700; color: #e2ecf7;")
        m_sub = QLabel("MATCHES")
        m_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        m_sub.setStyleSheet("font-size: 9.5px; color: #70889e; font-weight: 700;")
        m_col.addWidget(m_lbl)
        m_col.addWidget(m_sub)
        layout.addLayout(m_col, stretch=1)

        # Win Rate + inline emerald bar
        wr_col = QVBoxLayout()
        wr_col.setAlignment(Qt.AlignmentFlag.AlignCenter)
        wr_col.setSpacing(4)
        wr_lbl = QLabel(f"{plane.win_rate_pct:.0f}%")
        wr_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        wr_color = "#22c55e" if plane.win_rate_pct >= 50 else "#f4f8fc"
        wr_lbl.setStyleSheet(f"font-size: 13.5px; font-weight: 700; color: {wr_color};")
        wr_col.addWidget(wr_lbl)
        wr_col.addWidget(_mini_wr_bar(plane.win_rate_pct))
        layout.addLayout(wr_col, stretch=1)

        # MVPs (magenta)
        mvp_col = QVBoxLayout()
        mvp_col.setAlignment(Qt.AlignmentFlag.AlignCenter)
        mvp_lbl = QLabel(f"{plane.mvps:,}")
        mvp_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        mvp_lbl.setStyleSheet("font-size: 14px; font-weight: 700; color: #f43f8e;")
        mvp_sub = QLabel("MVPS")
        mvp_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        mvp_sub.setStyleSheet("font-size: 9.5px; color: #70889e; font-weight: 700;")
        mvp_col.addWidget(mvp_lbl)
        mvp_col.addWidget(mvp_sub)
        layout.addLayout(mvp_col, stretch=1)

        # Level badge
        lvl = QLabel(f"L{plane.plane_level}")
        lvl.setObjectName("ChipAccent")
        lvl.setFixedWidth(44)
        lvl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(lvl)

    def set_selected(self, selected: bool) -> None:
        self.setObjectName("AircraftCardSelected" if selected else "AircraftCard")
        self.style().unpolish(self)
        self.style().polish(self)

    def mousePressEvent(self, event) -> None:
        self.clicked.emit(self.family_id)
        super().mousePressEvent(event)


class _FleetGridCard(HudCornerFrame):
    """Cyber-HUD grid card with corner brackets and 4-box telemetry strip (Card View)."""

    clicked = pyqtSignal(str)

    def __init__(
        self,
        plane: AircraftStat,
        is_equipped: bool = False,
        selected: bool = False,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(accent="#22d3ee" if selected else "#1d4e63", parent=parent)
        self.family_id = plane.family_id
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.set_selected(selected)

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(10)

        # Top row: thumb + name/level/role + trophies
        top = QHBoxLayout()
        top.setSpacing(10)
        top.addWidget(AircraftThumbnail(plane.info.image_path, plane.info.name, width=76, height=46))

        mid = QVBoxLayout()
        mid.setSpacing(3)
        name_lbl = QLabel(plane.info.full_name)
        name_lbl.setStyleSheet("font-size: 14.5px; font-weight: 700; color: #f4f8fc;")
        mid.addWidget(name_lbl)

        meta_row = QHBoxLayout()
        meta_row.setSpacing(6)
        lvl_chip = QLabel(f"LVL {plane.plane_level}")
        lvl_chip.setObjectName("ChipAccent")
        meta_row.addWidget(lvl_chip)
        role_lbl = QLabel(plane.info.role.upper())
        role_lbl.setStyleSheet("font-size: 10.5px; font-weight: 600; color: #8aa4ba;")
        meta_row.addWidget(role_lbl)
        if is_equipped:
            eq = QLabel("ACTIVE")
            eq.setObjectName("ChipOwned")
            meta_row.addWidget(eq)
        meta_row.addStretch()
        mid.addLayout(meta_row)
        top.addLayout(mid, stretch=1)

        tr_col = QVBoxLayout()
        tr_col.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        tr_col.setSpacing(1)
        tr_val = QLabel(f"{plane.trophy_count:,}")
        tr_val.setAlignment(Qt.AlignmentFlag.AlignRight)
        tr_val.setStyleSheet("font-size: 17px; font-weight: 700; color: #f5c542;")
        tr_col.addWidget(tr_val)
        delta_txt, delta_col = _peak_delta_label(plane)
        tr_sub = QLabel(delta_txt)
        tr_sub.setAlignment(Qt.AlignmentFlag.AlignRight)
        tr_sub.setStyleSheet(f"font-size: 10px; font-weight: 700; color: {delta_col};")
        tr_col.addWidget(tr_sub)
        top.addLayout(tr_col)
        root.addLayout(top)

        # Recent 20-match win/loss form pips
        root.addWidget(FormPipsWidget(plane.recent_games_won))

        # Bottom 4-box telemetry strip
        strip = QHBoxLayout()
        strip.setSpacing(6)
        strip.addWidget(self._stat_box("MATCHES", f"{plane.matches_played:,}", "#f4f8fc"))
        strip.addWidget(
            self._stat_box(
                "WIN RATE",
                f"{plane.win_rate_pct:.0f}%",
                "#22c55e" if plane.win_rate_pct >= 50 else "#f4f8fc",
                bar_val=plane.win_rate_pct,
            )
        )
        strip.addWidget(self._stat_box("PEAK", f"{plane.highest_trophy_count:,}", "#38e8ff"))
        strip.addWidget(self._stat_box("MVPS", f"{plane.mvps:,}", "#f43f8e"))
        root.addLayout(strip)

    @staticmethod
    def _stat_box(label: str, value: str, color: str, bar_val: Optional[float] = None) -> QFrame:
        box = QFrame()
        box.setObjectName("SpecCell")
        lay = QVBoxLayout(box)
        lay.setContentsMargins(8, 6, 8, 6)
        lay.setSpacing(2)
        l = QLabel(label)
        l.setAlignment(Qt.AlignmentFlag.AlignCenter)
        l.setStyleSheet("font-size: 9.5px; font-weight: 700; color: #7e97ad; letter-spacing: 0.7px;")
        v = QLabel(value)
        v.setAlignment(Qt.AlignmentFlag.AlignCenter)
        v.setStyleSheet(f"font-size: 14px; font-weight: 700; color: {color};")
        lay.addWidget(l)
        lay.addWidget(v)
        if bar_val is not None:
            lay.addWidget(_mini_wr_bar(bar_val))
        return box

    def set_selected(self, selected: bool) -> None:
        self.set_accent("#22d3ee" if selected else "#1d4e63")
        self.setObjectName("AircraftCardSelected" if selected else "AircraftCard")
        self.style().unpolish(self)
        self.style().polish(self)

    def mousePressEvent(self, event) -> None:
        self.clicked.emit(self.family_id)
        super().mousePressEvent(event)


class FleetView(QWidget):
    """Split view: Pilot's fleet (List or Card Grid toggle) on left, High-Res Inspector on right."""

    def __init__(
        self,
        on_reset_baseline: Callable[[], None],
        settings: Optional[SettingsStore] = None,
        initial_view_mode: str = "cards",
        on_view_mode_changed: Optional[Callable[[str], None]] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._settings = settings
        self._account: Optional[AccountStats] = None
        self._selected_family: Optional[str] = None
        saved_mode = str(settings.get("fleet_view_mode", initial_view_mode)) if settings else initial_view_mode
        self._view_mode: str = saved_mode if saved_mode in ("list", "cards") else "cards"
        self._on_view_mode_changed = on_view_mode_changed
        self._items: List[QWidget] = []
        self._card_grid: Optional[QGridLayout] = None
        self._card_cols: int = 2
        self._responsive_timer = QTimer(self)
        self._responsive_timer.setSingleShot(True)
        self._responsive_timer.timeout.connect(self._sync_responsive_card_cols)

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 14, 14, 14)
        root.setSpacing(10)

        # Header + Filter bar
        bar = QHBoxLayout()
        bar.setSpacing(8)

        self.db_title = QLabel(">_ AIRCRAFT DATABASE // 0 AIRCRAFT")
        self.db_title.setObjectName("SectionHeader")
        bar.addWidget(self.db_title)
        bar.addStretch()

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Filter fleet by name, role, or mod...")
        self.search_input.setMinimumWidth(210)
        self.search_input.textChanged.connect(self._render_items)
        bar.addWidget(self.search_input)

        self.role_filter = QComboBox()
        self.role_filter.addItems(
            ["All Roles", "Light Fighter", "Medium Fighter", "Heavy Fighter", "Interceptor", "Attack"]
        )
        if self._settings:
            idx = self.role_filter.findText(str(self._settings.get("fleet_role_filter", "All Roles")))
            if idx >= 0:
                self.role_filter.setCurrentIndex(idx)
        self.role_filter.currentTextChanged.connect(self._on_controls_changed)
        bar.addWidget(self.role_filter)

        self.sort_combo = QComboBox()
        self.sort_combo.addItems(["Trophies", "Matches", "Win Rate", "MVPs", "Level", "Name"])
        if self._settings:
            idx = self.sort_combo.findText(str(self._settings.get("fleet_sort_by", "Trophies")))
            if idx >= 0:
                self.sort_combo.setCurrentIndex(idx)
        self.sort_combo.currentTextChanged.connect(self._on_controls_changed)
        bar.addWidget(self.sort_combo)

        # List / Cards view toggle buttons
        self.list_mode_btn = QPushButton("☰ List")
        self.list_mode_btn.setCheckable(True)
        self.list_mode_btn.clicked.connect(lambda: self.set_view_mode("list"))
        bar.addWidget(self.list_mode_btn)

        self.cards_mode_btn = QPushButton("⊞ Cards")
        self.cards_mode_btn.setCheckable(True)
        self.cards_mode_btn.clicked.connect(lambda: self.set_view_mode("cards"))
        bar.addWidget(self.cards_mode_btn)

        reset_btn = QPushButton("Reset Delta")
        reset_btn.clicked.connect(on_reset_baseline)
        bar.addWidget(reset_btn)
        root.addLayout(bar)

        self._sync_toggle_buttons()

        # Splitter: Fleet list/grid + Inspector
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.setChildrenCollapsible(False)
        self.splitter.setHandleWidth(6)

        self._left_scroll = QScrollArea()
        self._left_scroll.setWidgetResizable(True)
        self._left_scroll.setMinimumWidth(380)
        self._left_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._list_host = QWidget()
        self._list_layout = QVBoxLayout(self._list_host)
        self._list_layout.setContentsMargins(0, 0, 8, 0)
        self._list_layout.setSpacing(8)
        self._list_layout.addStretch()
        self._left_scroll.setWidget(self._list_host)
        self._left_scroll.installEventFilter(self)

        self.inspector = AircraftInspectorPanel()

        self.splitter.addWidget(self._left_scroll)
        self.splitter.addWidget(self.inspector)
        self.splitter.setStretchFactor(0, 3)
        self.splitter.setStretchFactor(1, 2)
        saved_sizes = self._settings.get("fleet_splitter_sizes") if self._settings else None
        if isinstance(saved_sizes, list) and len(saved_sizes) == 2 and all(isinstance(x, int) and x > 100 for x in saved_sizes):
            self.splitter.setSizes(saved_sizes)
        else:
            self.splitter.setSizes([780, 460])
        self.splitter.splitterMoved.connect(self._on_splitter_moved)
        root.addWidget(self.splitter, stretch=1)

    def _on_controls_changed(self) -> None:
        if self._settings:
            self._settings.set("fleet_role_filter", self.role_filter.currentText())
            self._settings.set("fleet_sort_by", self.sort_combo.currentText())
        self._render_items()

    def _two_col_min_width(self) -> int:
        if not self._items:
            return 780
        max_card_min = max(w.minimumSizeHint().width() for w in self._items)
        # 2 cards + grid spacing (10) + right margin (8) + scrollbar (12) + 8px safety buffer
        return max(740, max_card_min * 2 + 38)

    def _desired_card_cols(self) -> int:
        # Use the outer QScrollArea width (unaffected by vertical scrollbar show/hide)
        w = self._left_scroll.width()
        if w <= 100:
            sizes = self.splitter.sizes()
            if sizes and sizes[0] > 100:
                w = sizes[0]
            else:
                return self._card_cols
        min_2col = self._two_col_min_width()
        # Hysteresis band (+24px) prevents any oscillation around the exact breakpoint
        if self._card_cols == 2:
            return 1 if w < min_2col else 2
        return 2 if w >= (min_2col + 24) else 1

    def _schedule_responsive_sync(self) -> None:
        if self._view_mode == "cards" and not self._responsive_timer.isActive():
            self._responsive_timer.start(0)

    def _relayout_cards(self, cols: int) -> None:
        if self._card_grid is None or not self._items:
            self._render_items()
            return
        self._list_host.setUpdatesEnabled(False)
        try:
            for card in self._items:
                self._card_grid.removeWidget(card)
            for idx, card in enumerate(self._items):
                self._card_grid.addWidget(card, idx // cols, idx % cols)
        finally:
            self._list_host.setUpdatesEnabled(True)

    def _sync_responsive_card_cols(self) -> None:
        if self._view_mode != "cards":
            return
        desired = self._desired_card_cols()
        if desired != self._card_cols:
            self._card_cols = desired
            self._relayout_cards(desired)

    def eventFilter(self, obj, event) -> bool:
        if obj is self._left_scroll and event.type() == QEvent.Type.Resize:
            self._schedule_responsive_sync()
        return super().eventFilter(obj, event)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._schedule_responsive_sync()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._schedule_responsive_sync()

    def _on_splitter_moved(self, _pos: int, _index: int) -> None:
        if self._settings:
            self._settings.set("fleet_splitter_sizes", self.splitter.sizes())
        self._schedule_responsive_sync()

    def set_view_mode(self, mode: str) -> None:
        if mode not in ("list", "cards"):
            return
        self._view_mode = mode
        self._sync_toggle_buttons()
        if self._settings:
            self._settings.set("fleet_view_mode", mode)
        if self._on_view_mode_changed:
            self._on_view_mode_changed(mode)
        self._render_items()

    def _sync_toggle_buttons(self) -> None:
        is_list = self._view_mode == "list"
        self.list_mode_btn.setChecked(is_list)
        self.cards_mode_btn.setChecked(not is_list)
        self.list_mode_btn.setObjectName("PrimaryButton" if is_list else "")
        self.cards_mode_btn.setObjectName("PrimaryButton" if not is_list else "")
        for btn in (self.list_mode_btn, self.cards_mode_btn):
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def set_account(self, account: Optional[AccountStats]) -> None:
        self._account = account
        count = len(account.aircraft) if account else 0
        self.db_title.setText(f">_ AIRCRAFT DATABASE // {count} AIRCRAFT")
        if account and account.aircraft:
            if not self._selected_family or self._selected_family not in account.owned_by_family:
                self._selected_family = account.aircraft[0].family_id
        else:
            self._selected_family = None
        self._render_items()

    def _render_items(self) -> None:
        while self._list_layout.count():
            item = self._list_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        self._items.clear()
        self._card_grid = None

        if not self._account or not self._account.aircraft:
            empty = QLabel("Sign in and refresh to view your fleet.")
            empty.setStyleSheet("color: #7f99b0; padding: 20px;")
            self._list_layout.addWidget(empty)
            self._list_layout.addStretch()
            return

        query = self.search_input.text().strip().lower()
        role_sel = self.role_filter.currentText()
        sort_by = self.sort_combo.currentText()

        planes = []
        for p in self._account.aircraft:
            if role_sel != "All Roles" and p.info.role != role_sel:
                continue
            if query:
                hay = f"{p.info.full_name} {p.info.role} {p.mods_summary} {p.family_id}".lower()
                if query not in hay:
                    continue
            planes.append(p)

        if sort_by == "Matches":
            planes.sort(key=lambda a: a.matches_played, reverse=True)
        elif sort_by == "Win Rate":
            planes.sort(key=lambda a: a.win_rate_pct, reverse=True)
        elif sort_by == "MVPs":
            planes.sort(key=lambda a: a.mvps, reverse=True)
        elif sort_by == "Level":
            planes.sort(key=lambda a: a.plane_level, reverse=True)
        elif sort_by == "Name":
            planes.sort(key=lambda a: a.info.full_name.lower())
        else:
            planes.sort(key=lambda a: (a.trophy_count, a.matches_played), reverse=True)

        if not planes:
            lbl = QLabel("No aircraft match your filter.")
            lbl.setStyleSheet("color: #7f99b0; padding: 16px;")
            self._list_layout.addWidget(lbl)
            self._list_layout.addStretch()
            return

        if self._selected_family not in {p.family_id for p in planes}:
            self._selected_family = planes[0].family_id

        if self._view_mode == "list":
            for plane in planes:
                row = _FleetListRow(
                    plane,
                    is_equipped=(plane.family_id == self._account.equipped_family_id),
                    selected=(plane.family_id == self._selected_family),
                )
                row.clicked.connect(self._on_select)
                self._list_layout.addWidget(row)
                self._items.append(row)
        else:
            grid_host = QWidget()
            grid = QGridLayout(grid_host)
            grid.setContentsMargins(0, 0, 0, 0)
            grid.setSpacing(10)
            self._card_grid = grid
            for plane in planes:
                card = _FleetGridCard(
                    plane,
                    is_equipped=(plane.family_id == self._account.equipped_family_id),
                    selected=(plane.family_id == self._selected_family),
                )
                card.clicked.connect(self._on_select)
                self._items.append(card)
            cols = self._desired_card_cols()
            self._card_cols = cols
            for idx, card in enumerate(self._items):
                grid.addWidget(card, idx // cols, idx % cols)
            self._list_layout.addWidget(grid_host)

        self._list_layout.addStretch()
        self._sync_inspector()

    def _on_select(self, family_id: str) -> None:
        self._selected_family = family_id
        for widget in self._items:
            if hasattr(widget, "set_selected") and hasattr(widget, "family_id"):
                widget.set_selected(widget.family_id == family_id)  # type: ignore[attr-defined]
        self._sync_inspector()

    def _sync_inspector(self) -> None:
        if not self._account or not self._selected_family:
            return
        owned = self._account.owned_by_family.get(self._selected_family)
        if owned:
            self.inspector.show_aircraft(owned.info, owned=owned)
