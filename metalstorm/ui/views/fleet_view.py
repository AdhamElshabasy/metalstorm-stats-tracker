"""Visual Fleet tab with clickable high-res aircraft cards and live Aircraft Inspector."""

from __future__ import annotations

from typing import Callable, List, Optional

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from metalstorm.core.models import AccountStats, AircraftStat
from metalstorm.ui.widgets.aircraft_art import AircraftThumbnail, FormPipsWidget
from metalstorm.ui.widgets.aircraft_inspector import AircraftInspectorPanel


class _FleetAircraftCard(QFrame):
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
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(12)

        thumb = AircraftThumbnail(plane.info.image_path, plane.info.name, width=88, height=50)
        layout.addWidget(thumb)

        mid = QVBoxLayout()
        mid.setSpacing(4)

        title_row = QHBoxLayout()
        title_row.setSpacing(6)
        name_lbl = QLabel(plane.info.full_name)
        name_lbl.setStyleSheet("font-size: 15.5px; font-weight: 700; color: #f4f8fc;")
        title_row.addWidget(name_lbl)

        if is_equipped:
            eq = QLabel("ACTIVE")
            eq.setObjectName("ChipAccent")
            title_row.addWidget(eq)
        title_row.addStretch()
        mid.addLayout(title_row)

        sub_lbl = QLabel(f"{plane.info.role}  •  Lv.{plane.plane_level}  •  {plane.matches_played:,} matches")
        sub_lbl.setStyleSheet("font-family: 'Segoe UI', Arial, sans-serif; font-size: 12.5px; color: #b6c8db;")
        mid.addWidget(sub_lbl)

        pips = FormPipsWidget(plane.recent_games_won)
        mid.addWidget(pips)

        layout.addLayout(mid, stretch=1)

        right = QVBoxLayout()
        right.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        right.setSpacing(5)

        trophy_chip = QLabel(f"★ {plane.trophy_count:,}")
        trophy_chip.setObjectName("ChipGold")
        trophy_chip.setAlignment(Qt.AlignmentFlag.AlignCenter)
        right.addWidget(trophy_chip)

        wr_chip = QLabel(f"{plane.win_rate_pct:.0f}% WR")
        wr_chip.setObjectName("ChipAccent" if plane.win_rate_pct >= 55 else "Chip")
        wr_chip.setAlignment(Qt.AlignmentFlag.AlignCenter)
        right.addWidget(wr_chip)

        layout.addLayout(right)

    def set_selected(self, selected: bool) -> None:
        self.setObjectName("AircraftCardSelected" if selected else "AircraftCard")
        self.style().unpolish(self)
        self.style().polish(self)

    def mousePressEvent(self, event) -> None:
        self.clicked.emit(self.family_id)
        super().mousePressEvent(event)


class FleetView(QWidget):
    """Split view: Pilot's owned aircraft cards on left, High-Res Aircraft Inspector on right."""

    def __init__(self, on_reset_baseline: Callable[[], None], parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._account: Optional[AccountStats] = None
        self._selected_family: Optional[str] = None
        self._cards: List[_FleetAircraftCard] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 14, 14, 14)
        root.setSpacing(10)

        # Filter bar
        bar = QHBoxLayout()
        bar.setSpacing(8)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Filter your fleet by name, role, or mod...")
        self.search_input.textChanged.connect(self._render_cards)
        bar.addWidget(self.search_input, stretch=2)

        self.role_filter = QComboBox()
        self.role_filter.addItems(
            ["All Roles", "Light Fighter", "Medium Fighter", "Heavy Fighter", "Interceptor", "Attack"]
        )
        self.role_filter.currentTextChanged.connect(self._render_cards)
        bar.addWidget(self.role_filter)

        self.sort_combo = QComboBox()
        self.sort_combo.addItems(["Trophies", "Matches", "Win Rate", "Level", "Name"])
        self.sort_combo.currentTextChanged.connect(self._render_cards)
        bar.addWidget(self.sort_combo)

        reset_btn = QPushButton("Reset Session Delta")
        reset_btn.clicked.connect(on_reset_baseline)
        bar.addWidget(reset_btn)
        root.addLayout(bar)

        # Splitter: Cards list + Inspector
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
        self._list_layout.setSpacing(8)
        self._list_layout.addStretch()
        left_scroll.setWidget(self._list_host)

        self.inspector = AircraftInspectorPanel()

        splitter.addWidget(left_scroll)
        splitter.addWidget(self.inspector)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)
        splitter.setSizes([740, 480])
        root.addWidget(splitter, stretch=1)

    def set_account(self, account: Optional[AccountStats]) -> None:
        self._account = account
        if account and account.aircraft:
            if not self._selected_family or self._selected_family not in account.owned_by_family:
                self._selected_family = account.aircraft[0].family_id
        else:
            self._selected_family = None
        self._render_cards()

    def _render_cards(self) -> None:
        while self._list_layout.count():
            item = self._list_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        self._cards.clear()

        if not self._account or not self._account.aircraft:
            empty = QLabel("Sign in and refresh to view your fleet.")
            empty.setStyleSheet("color: #6d7f95; padding: 20px;")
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
        elif sort_by == "Level":
            planes.sort(key=lambda a: a.plane_level, reverse=True)
        elif sort_by == "Name":
            planes.sort(key=lambda a: a.info.full_name.lower())
        else:
            planes.sort(key=lambda a: (a.trophy_count, a.matches_played), reverse=True)

        if not planes:
            lbl = QLabel("No aircraft match your filter.")
            lbl.setStyleSheet("color: #6d7f95; padding: 16px;")
            self._list_layout.addWidget(lbl)
            self._list_layout.addStretch()
            return

        if self._selected_family not in {p.family_id for p in planes}:
            self._selected_family = planes[0].family_id

        for plane in planes:
            card = _FleetAircraftCard(
                plane,
                is_equipped=(plane.family_id == self._account.equipped_family_id),
                selected=(plane.family_id == self._selected_family),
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
        if not self._account or not self._selected_family:
            return
        owned = self._account.owned_by_family.get(self._selected_family)
        if owned:
            self.inspector.show_aircraft(owned.info, owned=owned)
