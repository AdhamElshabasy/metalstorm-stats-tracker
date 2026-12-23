"""Full Metalstorm Aircraft Catalog tab with List / Card Grid view toggle and High-Res Inspector."""

from __future__ import annotations

from typing import Callable, Dict, List, Optional

from PyQt6.QtCore import QEvent, Qt, QTimer, pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from metalstorm.core.catalog import AircraftInfo, get_all_aircraft
from metalstorm.core.models import AccountStats, AircraftStat
from metalstorm.core.settings import SettingsStore
from metalstorm.ui.widgets.aircraft_art import AircraftThumbnail
from metalstorm.ui.widgets.aircraft_inspector import AircraftInspectorPanel
from metalstorm.ui.widgets.hud_icons import HudCornerFrame


class _CatalogListRow(QFrame):
    """Compact horizontal tactical row for Full Catalog (List View)."""

    clicked = pyqtSignal(str)

    def __init__(
        self,
        info: AircraftInfo,
        owned: Optional[AircraftStat],
        selected: bool = False,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.family_id = info.family_id
        self._owned = owned is not None
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.set_selected(selected)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 9, 14, 9)
        layout.setSpacing(12)

        layout.addWidget(
            AircraftThumbnail(
                info.image_path,
                info.name,
                width=74,
                height=44,
            )
        )

        # Name + Role + Status
        name_col = QVBoxLayout()
        name_col.setSpacing(2)
        top = QHBoxLayout()
        top.setSpacing(6)
        name_lbl = QLabel(info.full_name)
        name_lbl.setStyleSheet(
            "font-size: 14.5px; font-weight: 700; color: #f4f8fc;"
            if self._owned
            else "font-size: 14.5px; font-weight: 600; color: #d0dfee;"
        )
        top.addWidget(name_lbl)

        if owned:
            status = QLabel(f"OWNED LV.{owned.plane_level}")
            status.setObjectName("ChipOwned")
        else:
            status = QLabel("LOCKED")
            status.setObjectName("ChipLocked")
        top.addWidget(status)
        top.addStretch()
        name_col.addLayout(top)

        cls_lbl = QLabel(f"CLASS: {info.role.upper()}")
        cls_lbl.setStyleSheet("font-size: 11px; font-weight: 600; color: #7fa2b8; letter-spacing: 0.6px;")
        name_col.addWidget(cls_lbl)
        layout.addLayout(name_col, stretch=3)

        # Quick numeric columns: HP, Speed, Radar, Turn
        for val_txt, sub_txt, color in (
            (f"{info.health}" if info.health else "—", "HP", "#22c55e"),
            (f"{info.top_speed_ab}" if info.top_speed_ab else "—", "KM/H", "#38e8ff"),
            (f"{info.radar_range:.1f}" if info.radar_range else "—", "RADAR", "#e2ecf7"),
            (f"{info.turn_rate:.1f}°" if info.turn_rate else "—", "TURN", "#f5c542"),
        ):
            col = QVBoxLayout()
            col.setAlignment(Qt.AlignmentFlag.AlignCenter)
            col.setSpacing(1)
            v = QLabel(val_txt)
            v.setAlignment(Qt.AlignmentFlag.AlignCenter)
            v.setStyleSheet(f"font-size: 13.5px; font-weight: 700; color: {color};")
            s = QLabel(sub_txt)
            s.setAlignment(Qt.AlignmentFlag.AlignCenter)
            s.setStyleSheet("font-size: 9.5px; font-weight: 700; color: #70889e;")
            col.addWidget(v)
            col.addWidget(s)
            layout.addLayout(col, stretch=1)

        hl_chip = QLabel(f"HL {info.hangar_level}")
        hl_chip.setObjectName("ChipAccent" if self._owned else "Chip")
        hl_chip.setFixedWidth(54)
        hl_chip.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(hl_chip)

    def set_selected(self, selected: bool) -> None:
        if selected:
            self.setObjectName("AircraftCardSelected")
        else:
            self.setObjectName("AircraftCard" if self._owned else "AircraftCardLocked")
        self.style().unpolish(self)
        self.style().polish(self)

    def mousePressEvent(self, event) -> None:
        self.clicked.emit(self.family_id)
        super().mousePressEvent(event)


class _CatalogGridCard(HudCornerFrame):
    """Cyber-HUD grid card with corner brackets and 4-box flight spec strip (Card View)."""

    clicked = pyqtSignal(str)

    def __init__(
        self,
        info: AircraftInfo,
        owned: Optional[AircraftStat],
        selected: bool = False,
        parent: Optional[QWidget] = None,
    ) -> None:
        accent = "#22d3ee" if selected else ("#1f5c6e" if owned else "#182c3a")
        super().__init__(accent=accent, parent=parent)
        self.family_id = info.family_id
        self._owned = owned is not None
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.set_selected(selected)

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(10)

        # Top row: thumb + name/role/status + Hangar Level
        top = QHBoxLayout()
        top.setSpacing(10)
        top.addWidget(
            AircraftThumbnail(
                info.image_path,
                info.name,
                width=76,
                height=46,
            )
        )

        mid = QVBoxLayout()
        mid.setSpacing(3)
        name_lbl = QLabel(info.full_name)
        name_lbl.setStyleSheet(
            "font-size: 14.5px; font-weight: 700; color: #f4f8fc;"
            if self._owned
            else "font-size: 14.5px; font-weight: 600; color: #d0dfee;"
        )
        mid.addWidget(name_lbl)

        meta_row = QHBoxLayout()
        meta_row.setSpacing(6)
        if owned:
            status = QLabel(f"OWNED LV.{owned.plane_level}")
            status.setObjectName("ChipOwned")
        else:
            status = QLabel("LOCKED")
            status.setObjectName("ChipLocked")
        meta_row.addWidget(status)
        role_lbl = QLabel(info.role.upper())
        role_lbl.setStyleSheet("font-size: 10.5px; font-weight: 600; color: #8aa4ba;")
        meta_row.addWidget(role_lbl)
        meta_row.addStretch()
        mid.addLayout(meta_row)
        top.addLayout(mid, stretch=1)

        hl_chip = QLabel(f"HL {info.hangar_level}")
        hl_chip.setObjectName("ChipAccent" if self._owned else "Chip")
        top.addWidget(hl_chip)
        root.addLayout(top)

        # Bottom 4-box spec strip
        strip = QHBoxLayout()
        strip.setSpacing(6)
        strip.addWidget(self._spec_box("HEALTH", f"{info.health}" if info.health else "—", "#22c55e"))
        strip.addWidget(self._spec_box("SPEED", f"{info.top_speed_ab}" if info.top_speed_ab else "—", "#38e8ff"))
        strip.addWidget(self._spec_box("RADAR", f"{info.radar_range:.1f}km" if info.radar_range else "—", "#e2ecf7"))
        strip.addWidget(self._spec_box("TURN", f"{info.turn_rate:.1f}°" if info.turn_rate else "—", "#f5c542"))
        root.addLayout(strip)

    @staticmethod
    def _spec_box(label: str, value: str, color: str) -> QFrame:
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
        v.setStyleSheet(f"font-size: 13.5px; font-weight: 700; color: {color};")
        lay.addWidget(l)
        lay.addWidget(v)
        return box

    def set_selected(self, selected: bool) -> None:
        self.set_accent(
            "#22d3ee" if selected else ("#1f5c6e" if self._owned else "#182c3a")
        )
        if selected:
            self.setObjectName("AircraftCardSelected")
        else:
            self.setObjectName("AircraftCard" if self._owned else "AircraftCardLocked")
        self.style().unpolish(self)
        self.style().polish(self)

    def mousePressEvent(self, event) -> None:
        self.clicked.emit(self.family_id)
        super().mousePressEvent(event)


class FullCatalogView(QWidget):
    """Browse all Metalstorm aircraft with List / Card Grid toggle, high-res renders, and specs."""

    def __init__(
        self,
        settings: Optional[SettingsStore] = None,
        initial_view_mode: str = "cards",
        on_view_mode_changed: Optional[Callable[[str], None]] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._settings = settings
        self._all_planes: List[AircraftInfo] = get_all_aircraft()
        self._planes_by_id: Dict[str, AircraftInfo] = {p.family_id: p for p in self._all_planes}
        self._account: Optional[AccountStats] = None
        self._selected_family: Optional[str] = self._all_planes[0].family_id if self._all_planes else None
        saved_mode = str(settings.get("catalog_view_mode", initial_view_mode)) if settings else initial_view_mode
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

        # Controls bar
        bar = QHBoxLayout()
        bar.setSpacing(8)

        self.db_title = QLabel(f">_ FULL CATALOG // {len(self._all_planes)} AIRCRAFT")
        self.db_title.setObjectName("SectionHeader")
        bar.addWidget(self.db_title)
        bar.addStretch()

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search aircraft, role, or trait...")
        self.search_input.setMinimumWidth(190)
        self.search_input.textChanged.connect(self._render_items)
        bar.addWidget(self.search_input)

        self.ownership_filter = QComboBox()
        self.ownership_filter.addItems(["All Aircraft", "Owned Only", "Locked Only"])
        if self._settings:
            idx = self.ownership_filter.findText(str(self._settings.get("catalog_ownership_filter", "All Aircraft")))
            if idx >= 0:
                self.ownership_filter.setCurrentIndex(idx)
        self.ownership_filter.currentTextChanged.connect(self._on_controls_changed)
        bar.addWidget(self.ownership_filter)

        self.role_filter = QComboBox()
        self.role_filter.addItems(
            ["All Roles", "Light Fighter", "Medium Fighter", "Heavy Fighter", "Interceptor", "Attack"]
        )
        if self._settings:
            idx = self.role_filter.findText(str(self._settings.get("catalog_role_filter", "All Roles")))
            if idx >= 0:
                self.role_filter.setCurrentIndex(idx)
        self.role_filter.currentTextChanged.connect(self._on_controls_changed)
        bar.addWidget(self.role_filter)

        self.sort_combo = QComboBox()
        self.sort_combo.addItems(["Hangar Level", "Name", "Health", "Top Speed", "Radar Range", "Turn Rate"])
        if self._settings:
            idx = self.sort_combo.findText(str(self._settings.get("catalog_sort_by", "Hangar Level")))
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

        self.count_lbl = QLabel("")
        self.count_lbl.setObjectName("Chip")
        bar.addWidget(self.count_lbl)
        root.addLayout(bar)

        self._sync_toggle_buttons()

        # Split view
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
        saved_sizes = self._settings.get("catalog_splitter_sizes") if self._settings else None
        if isinstance(saved_sizes, list) and len(saved_sizes) == 2 and all(isinstance(x, int) and x > 100 for x in saved_sizes):
            self.splitter.setSizes(saved_sizes)
        else:
            self.splitter.setSizes([780, 460])
        self.splitter.splitterMoved.connect(self._on_splitter_moved)
        root.addWidget(self.splitter, stretch=1)

        self._render_items()

    def _on_controls_changed(self) -> None:
        if self._settings:
            self._settings.set("catalog_ownership_filter", self.ownership_filter.currentText())
            self._settings.set("catalog_role_filter", self.role_filter.currentText())
            self._settings.set("catalog_sort_by", self.sort_combo.currentText())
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
            self._settings.set("catalog_splitter_sizes", self.splitter.sizes())
        self._schedule_responsive_sync()

    def set_view_mode(self, mode: str) -> None:
        if mode not in ("list", "cards"):
            return
        self._view_mode = mode
        self._sync_toggle_buttons()
        if self._settings:
            self._settings.set("catalog_view_mode", mode)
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
        self._render_items()

    def _render_items(self) -> None:
        while self._list_layout.count():
            item = self._list_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        self._items.clear()
        self._card_grid = None

        owned_map = self._account.owned_by_family if self._account else {}
        query = self.search_input.text().strip().lower()
        own_sel = self.ownership_filter.currentText()
        role_sel = self.role_filter.currentText()
        sort_by = self.sort_combo.currentText()

        filtered: List[AircraftInfo] = []
        for p in self._all_planes:
            is_owned = p.family_id in owned_map
            if own_sel == "Owned Only" and not is_owned:
                continue
            if own_sel == "Locked Only" and is_owned:
                continue
            if role_sel != "All Roles" and p.role != role_sel:
                continue
            if query:
                hay = f"{p.full_name} {p.role} {' '.join(p.traits)} {p.family_id}".lower()
                if query not in hay:
                    continue
            filtered.append(p)

        if sort_by == "Name":
            filtered.sort(key=lambda a: a.full_name.lower())
        elif sort_by == "Health":
            filtered.sort(key=lambda a: a.health, reverse=True)
        elif sort_by == "Top Speed":
            filtered.sort(key=lambda a: a.top_speed_ab, reverse=True)
        elif sort_by == "Radar Range":
            filtered.sort(key=lambda a: a.radar_range, reverse=True)
        elif sort_by == "Turn Rate":
            filtered.sort(key=lambda a: a.turn_rate, reverse=True)
        else:
            filtered.sort(key=lambda a: (a.hangar_level, a.full_name.lower()))

        self.count_lbl.setText(f"{len(filtered)} / {len(self._all_planes)}")

        if not filtered:
            lbl = QLabel("No aircraft match your filters.")
            lbl.setStyleSheet("color: #7f99b0; padding: 16px;")
            self._list_layout.addWidget(lbl)
            self._list_layout.addStretch()
            return

        if self._selected_family not in {p.family_id for p in filtered}:
            self._selected_family = filtered[0].family_id

        if self._view_mode == "list":
            for info in filtered:
                row = _CatalogListRow(
                    info=info,
                    owned=owned_map.get(info.family_id),
                    selected=(info.family_id == self._selected_family),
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
            for info in filtered:
                card = _CatalogGridCard(
                    info=info,
                    owned=owned_map.get(info.family_id),
                    selected=(info.family_id == self._selected_family),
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
        if not self._selected_family:
            return
        info = self._planes_by_id.get(self._selected_family)
        if not info:
            return
        owned = self._account.owned_by_family.get(self._selected_family) if self._account else None
        self.inspector.show_aircraft(info, owned=owned)
