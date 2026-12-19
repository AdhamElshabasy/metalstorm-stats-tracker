"""Full Metalstorm Aircraft Catalog tab (all 46 aircraft with high-res renders & specs)."""

from __future__ import annotations

from typing import Dict, List, Optional

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QScrollArea,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from metalstorm.core.catalog import AircraftInfo, get_all_aircraft
from metalstorm.core.models import AccountStats, AircraftStat
from metalstorm.ui.widgets.aircraft_art import AircraftThumbnail
from metalstorm.ui.widgets.aircraft_inspector import AircraftInspectorPanel


class _CatalogAircraftCard(QFrame):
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
        layout.setContentsMargins(12, 9, 12, 9)
        layout.setSpacing(12)

        thumb = AircraftThumbnail(info.image_path, info.name, width=84, height=46)
        layout.addWidget(thumb)

        mid = QVBoxLayout()
        mid.setSpacing(3)

        top_row = QHBoxLayout()
        top_row.setSpacing(6)
        name_lbl = QLabel(info.full_name)
        name_lbl.setStyleSheet(
            "font-size: 15px; font-weight: 700; color: #f4f8fc;"
            if self._owned
            else "font-size: 15px; font-weight: 600; color: #d0dfee;"
        )
        top_row.addWidget(name_lbl)

        status = QLabel(f"OWNED LV.{owned.plane_level}" if owned else "LOCKED")
        status.setObjectName("ChipOwned" if owned else "ChipLocked")
        top_row.addWidget(status)
        top_row.addStretch()
        mid.addLayout(top_row)

        specs_str = (
            f"{info.role}  •  HP {info.health}  •  {info.top_speed_ab} km/h  •  Radar {info.radar_range} km"
            if info.stats
            else info.role
        )
        sub_lbl = QLabel(specs_str)
        sub_lbl.setStyleSheet("font-family: 'Segoe UI', Arial, sans-serif; font-size: 12.5px; color: #b6c8db;")
        mid.addWidget(sub_lbl)
        layout.addLayout(mid, stretch=1)

        hl_chip = QLabel(f"HL {info.hangar_level}")
        hl_chip.setObjectName("ChipAccent" if self._owned else "Chip")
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


class FullCatalogView(QWidget):
    """Browse all 46 Metalstorm aircraft with high-res renders, specs, and ownership status."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._all_planes: List[AircraftInfo] = get_all_aircraft()
        self._planes_by_id: Dict[str, AircraftInfo] = {p.family_id: p for p in self._all_planes}
        self._account: Optional[AccountStats] = None
        self._selected_family: Optional[str] = self._all_planes[0].family_id if self._all_planes else None
        self._cards: List[_CatalogAircraftCard] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 14, 14, 14)
        root.setSpacing(10)

        # Controls bar
        bar = QHBoxLayout()
        bar.setSpacing(8)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search all aircraft by name, role, or trait...")
        self.search_input.textChanged.connect(self._render_cards)
        bar.addWidget(self.search_input, stretch=2)

        self.ownership_filter = QComboBox()
        self.ownership_filter.addItems(["All Aircraft", "Owned Only", "Locked Only"])
        self.ownership_filter.currentTextChanged.connect(self._render_cards)
        bar.addWidget(self.ownership_filter)

        self.role_filter = QComboBox()
        self.role_filter.addItems(
            ["All Roles", "Light Fighter", "Medium Fighter", "Heavy Fighter", "Interceptor", "Attack"]
        )
        self.role_filter.currentTextChanged.connect(self._render_cards)
        bar.addWidget(self.role_filter)

        self.sort_combo = QComboBox()
        self.sort_combo.addItems(["Hangar Level", "Name", "Health", "Top Speed", "Radar Range", "Turn Rate"])
        self.sort_combo.currentTextChanged.connect(self._render_cards)
        bar.addWidget(self.sort_combo)

        self.count_lbl = QLabel("")
        self.count_lbl.setObjectName("Chip")
        bar.addWidget(self.count_lbl)
        root.addLayout(bar)

        # Split view
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.setHandleWidth(6)

        left_scroll = QScrollArea()
        left_scroll.setWidgetResizable(True)
        left_scroll.setMinimumWidth(520)
        left_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._list_host = QWidget()
        self._list_layout = QVBoxLayout(self._list_host)
        self._list_layout.setContentsMargins(0, 0, 8, 0)
        self._list_layout.setSpacing(7)
        self._list_layout.addStretch()
        left_scroll.setWidget(self._list_host)

        self.inspector = AircraftInspectorPanel()

        splitter.addWidget(left_scroll)
        splitter.addWidget(self.inspector)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)
        splitter.setSizes([740, 480])
        root.addWidget(splitter, stretch=1)

        self._render_cards()

    def set_account(self, account: Optional[AccountStats]) -> None:
        self._account = account
        self._render_cards()

    def _render_cards(self) -> None:
        while self._list_layout.count():
            item = self._list_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        self._cards.clear()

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
            lbl.setStyleSheet("color: #6d7f95; padding: 16px;")
            self._list_layout.addWidget(lbl)
            self._list_layout.addStretch()
            return

        if self._selected_family not in {p.family_id for p in filtered}:
            self._selected_family = filtered[0].family_id

        for info in filtered:
            card = _CatalogAircraftCard(
                info=info,
                owned=owned_map.get(info.family_id),
                selected=(info.family_id == self._selected_family),
            )
            card.clicked.connect(self._on_select)
            self._list_layout.addWidget(card)
            self._cards.append(card)
        self._list_layout.addStretch()

        self._sync_inspector()

    def _on_select(self, family_id: str) -> None:
        self._selected_family = family_id
        for card in self._cards:
            card.set_selected(card.family_id == family_id)
        self._sync_inspector()

    def _sync_inspector(self) -> None:
        if not self._selected_family:
            return
        info = self._planes_by_id.get(self._selected_family)
        if not info:
            return
        owned = self._account.owned_by_family.get(self._selected_family) if self._account else None
        self.inspector.show_aircraft(info, owned=owned)
