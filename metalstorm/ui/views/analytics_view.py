"""Over-time Stats History & Progression Analytics tab."""

from __future__ import annotations

from typing import Callable, Dict, List, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QVBoxLayout,
    QWidget,
)

from metalstorm.core.catalog import get_aircraft_info
from metalstorm.core.history import HistoryStore, StatSnapshot
from metalstorm.core.models import AccountStats
from metalstorm.core.settings import SettingsStore
from metalstorm.ui.widgets.charts import TrendChartWidget
from metalstorm.ui.widgets.hud_icons import HudCornerFrame, HudIcon
from metalstorm.ui.widgets.table_items import SortableItem


class _MiniSummaryCard(QFrame):
    def __init__(self, title: str, icon_kind: str, color: str, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("StatTile")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 10, 12, 10)
        lay.setSpacing(10)
        lay.addWidget(HudIcon(icon_kind, color=color, size=30, with_box=True))

        col = QVBoxLayout()
        col.setSpacing(2)
        self.title_lbl = QLabel(title)
        self.title_lbl.setObjectName("KpiTitle")
        col.addWidget(self.title_lbl)

        self.val_lbl = QLabel("—")
        self.val_lbl.setStyleSheet(f"font-size: 18px; font-weight: 700; color: {color};")
        col.addWidget(self.val_lbl)

        self.sub_lbl = QLabel(" ")
        self.sub_lbl.setStyleSheet("font-size: 11px; color: #8ea5bc;")
        col.addWidget(self.sub_lbl)
        lay.addLayout(col, stretch=1)

    def set_value(self, value: str, sub: str = "") -> None:
        self.val_lbl.setText(value)
        self.sub_lbl.setText(sub or " ")


class AnalyticsView(QWidget):
    """Displays over-time trophy/win-rate progression charts and snapshot history log."""

    RANGE_OPTIONS: List[tuple[str, Optional[int]]] = [
        ("1D", 1),
        ("7D", 7),
        ("30D", 30),
        ("90D", 90),
        ("All", None),
    ]

    def __init__(
        self,
        settings: Optional[SettingsStore] = None,
        on_history_cleared: Optional[Callable[[], None]] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._settings = settings
        self._store: Optional[HistoryStore] = None
        self._account: Optional[AccountStats] = None
        self._on_cleared = on_history_cleared
        saved_range = str(settings.get("analytics_range", "All")) if settings else "All"
        valid_ranges = {lbl for lbl, _ in self.RANGE_OPTIONS}
        self._active_range: str = saved_range if saved_range in valid_ranges else "All"
        self._range_buttons: Dict[str, QPushButton] = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(12)

        # Header + controls
        hdr = QHBoxLayout()
        hdr.setSpacing(10)
        hdr.addWidget(HudIcon("telemetry", color="#22d3ee", size=26, with_box=True))
        title = QLabel(">_ COMMAND HISTORY & PROGRESSION ANALYTICS")
        title.setObjectName("SectionHeader")
        hdr.addWidget(title)
        hdr.addStretch()

        range_row = QHBoxLayout()
        range_row.setSpacing(4)
        for lbl, _days in self.RANGE_OPTIONS:
            btn = QPushButton(lbl)
            btn.setCheckable(True)
            btn.setMinimumWidth(54)
            btn.setStyleSheet("padding: 6px 8px; font-size: 12px;")
            btn.clicked.connect(lambda _checked=False, k=lbl: self.set_range(k))
            range_row.addWidget(btn)
            self._range_buttons[lbl] = btn
        hdr.addLayout(range_row)
        self._sync_range_buttons()

        metric_lbl = QLabel("METRIC:")
        metric_lbl.setObjectName("KpiTitle")
        hdr.addWidget(metric_lbl)

        self.metric_combo = QComboBox()
        self.metric_combo.addItems(["Total Trophies", "Win Rate %", "Total Matches", "Total MVPs"])
        if self._settings:
            idx = self.metric_combo.findText(str(self._settings.get("analytics_metric", "Total Trophies")))
            if idx >= 0:
                self.metric_combo.setCurrentIndex(idx)
        self.metric_combo.currentTextChanged.connect(self._on_metric_changed)
        hdr.addWidget(self.metric_combo)

        self.clear_btn = QPushButton("Clear History")
        self.clear_btn.setObjectName("DangerButton")
        self.clear_btn.clicked.connect(self._confirm_clear)
        hdr.addWidget(self.clear_btn)
        root.addLayout(hdr)

        # Summary KPI row
        kpi_grid = QGridLayout()
        kpi_grid.setSpacing(10)
        self.card_snapshots = _MiniSummaryCard("Snapshots Saved", "telemetry", "#22d3ee")
        self.card_trophy_gain = _MiniSummaryCard("Tracked Trophy Gain", "trophy", "#f5c542")
        self.card_matches = _MiniSummaryCard("Tracked Matches", "jet", "#38e8ff")
        self.card_top_plane = _MiniSummaryCard("Top Rising Aircraft", "star", "#f43f8e")

        kpi_grid.addWidget(self.card_snapshots, 0, 0)
        kpi_grid.addWidget(self.card_trophy_gain, 0, 1)
        kpi_grid.addWidget(self.card_matches, 0, 2)
        kpi_grid.addWidget(self.card_top_plane, 0, 3)
        root.addLayout(kpi_grid)

        # Progression chart inside HUD corner frame
        chart_frame = HudCornerFrame(accent="#22d3ee")
        chart_frame.setObjectName("SectionGroupCard")
        cf_lay = QVBoxLayout(chart_frame)
        cf_lay.setContentsMargins(12, 12, 12, 12)
        self.chart = TrendChartWidget()
        cf_lay.addWidget(self.chart)
        root.addWidget(chart_frame)

        # Snapshot log table
        log_lbl = QLabel("RECORDED SNAPSHOTS (SAVED OFFLINE PER ACCOUNT)")
        log_lbl.setObjectName("KpiTitle")
        root.addWidget(log_lbl)

        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels(
            ["Timestamp", "Trophies", "Δ Trophies", "Matches", "Δ Matches", "Wins", "Win Rate", "MVPs"]
        )
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        th = self.table.horizontalHeader()
        th.setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        self.table.setColumnWidth(0, 195)
        for col in range(1, 8):
            th.setSectionResizeMode(col, QHeaderView.ResizeMode.Stretch)
        root.addWidget(self.table, stretch=1)

    def set_data(self, store: Optional[HistoryStore], account: Optional[AccountStats]) -> None:
        self._store = store
        self._account = account
        self._render_all()

    def set_range(self, label: str) -> None:
        if label not in self._range_buttons:
            return
        self._active_range = label
        if self._settings:
            self._settings.set("analytics_range", label)
        self._sync_range_buttons()
        self._render_all()

    def _sync_range_buttons(self) -> None:
        for lbl, btn in self._range_buttons.items():
            active = lbl == self._active_range
            btn.setChecked(active)
            btn.setObjectName("PrimaryButton" if active else "")
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def _active_range_days(self) -> Optional[int]:
        for lbl, days in self.RANGE_OPTIONS:
            if lbl == self._active_range:
                return days
        return None

    def _snapshots(self) -> List[StatSnapshot]:
        if not self._store or not self._account:
            return []
        return self._store.for_account_in_range(
            self._account.account_id,
            days=self._active_range_days(),
        )

    def _render_all(self) -> None:
        snaps = self._snapshots()
        if not snaps:
            self.card_snapshots.set_value("0", "Auto-recorded on refresh")
            self.card_trophy_gain.set_value("—", "Need 2+ snapshots")
            self.card_matches.set_value("—", "Need 2+ snapshots")
            self.card_top_plane.set_value("—", "No delta yet")
            self.chart.set_series([])
            self.table.setRowCount(0)
            return

        first, last = snaps[0], snaps[-1]
        d_tr = last.total_trophies - first.total_trophies
        d_m = last.total_matches - first.total_matches
        d_w = last.total_wins - first.total_wins

        self.card_snapshots.set_value(
            f"{len(snaps):,}",
            f"Saved in {self._store.history_path.name}" if self._store else "",
        )
        self.card_trophy_gain.set_value(
            f"{d_tr:+,}" if len(snaps) > 1 else f"{last.total_trophies:,}",
            f"Since {first.short_time}",
        )
        self.card_matches.set_value(
            f"{d_m:+,}" if len(snaps) > 1 else f"{last.total_matches:,}",
            f"{d_w:+,} wins" if len(snaps) > 1 else f"{last.total_wins:,} wins",
        )

        # Find aircraft with biggest trophy gain from first -> last snapshot
        best_fid, best_gain = None, 0
        for fid, cur_tr in last.per_plane_trophies.items():
            gain = cur_tr - first.per_plane_trophies.get(fid, cur_tr)
            if gain > best_gain:
                best_gain = gain
                best_fid = fid
        if best_fid and best_gain > 0:
            self.card_top_plane.set_value(get_aircraft_info(best_fid).full_name, f"+{best_gain:,} trophies")
        else:
            self.card_top_plane.set_value("—", "Play matches & refresh")

        self._render_chart()
        self._render_table(snaps)

    def _on_metric_changed(self, metric: str) -> None:
        if self._settings:
            self._settings.set("analytics_metric", metric)
        self._render_chart()

    def _render_chart(self) -> None:
        snaps = self._snapshots()
        metric = self.metric_combo.currentText()
        if metric == "Win Rate %":
            pts = [(s.short_time, s.win_rate_pct) for s in snaps]
            self.chart.set_series(pts, unit="%", color="#22c55e")
        elif metric == "Total Matches":
            pts = [(s.short_time, float(s.total_matches)) for s in snaps]
            self.chart.set_series(pts, unit="", color="#38e8ff")
        elif metric == "Total MVPs":
            pts = [(s.short_time, float(s.total_mvps)) for s in snaps]
            self.chart.set_series(pts, unit="", color="#f43f8e")
        else:
            pts = [(s.short_time, float(s.total_trophies)) for s in snaps]
            self.chart.set_series(pts, unit="", color="#f5c542")

    def _render_table(self, snaps: List[StatSnapshot]) -> None:
        self.table.setRowCount(len(snaps))
        # Display newest first
        for row_idx, i in enumerate(range(len(snaps) - 1, -1, -1)):
            s = snaps[i]
            prev = snaps[i - 1] if i > 0 else None
            d_tr = s.total_trophies - prev.total_trophies if prev else 0
            d_m = s.total_matches - prev.total_matches if prev else 0

            vals = [
                (s.short_time, s.timestamp, None),
                (f"{s.total_trophies:,}", s.total_trophies, "#f5c542"),
                (f"{d_tr:+,}" if prev else "—", d_tr, "#22c55e" if d_tr > 0 else ("#f87171" if d_tr < 0 else "#8ea5bc")),
                (f"{s.total_matches:,}", s.total_matches, None),
                (f"{d_m:+,}" if prev else "—", d_m, "#38e8ff" if d_m > 0 else "#8ea5bc"),
                (f"{s.total_wins:,}", s.total_wins, "#22c55e"),
                (f"{s.win_rate_pct:.1f}%", s.win_rate_pct, None),
                (f"{s.total_mvps:,}", s.total_mvps, "#f43f8e"),
            ]
            for col, (txt, skey, color) in enumerate(vals):
                item = SortableItem(txt, skey)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if color:
                    item.setForeground(QColor(color))
                self.table.setItem(row_idx, col, item)

    def _confirm_clear(self) -> None:
        if not self._store or not self._account:
            return
        reply = QMessageBox.warning(
            self,
            "Warning — Delete History Forever",
            "All recorded progression history for this account will be deleted forever and cannot be recovered.\n\n"
            "Are you sure you want to permanently delete it?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self._store.clear_account(self._account.account_id)
            self._render_all()
            if self._on_cleared:
                self._on_cleared()
