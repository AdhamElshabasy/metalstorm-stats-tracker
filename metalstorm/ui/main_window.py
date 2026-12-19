"""Main application window for the Metalstorm Live Stats Tracker."""

from __future__ import annotations

import json
import time
from typing import Dict, Optional

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QStatusBar,
    QTableWidget,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from metalstorm import __version__
from metalstorm.core.catalog import AIRCRAFT_CATALOG
from metalstorm.core.client import MetalstormClient
from metalstorm.core.history import HistoryStore, history_path_for_slot
from metalstorm.core.models import AccountStats, AuthRequiredError
from metalstorm.core.session import SessionManager
from metalstorm.core.settings import SettingsStore
from metalstorm.core.updater import ReleaseInfo, check_for_update, cleanup_old_executables
from metalstorm.ui.dialogs.about_dialog import AboutDialog
from metalstorm.ui.dialogs.otp_login import OtpLoginDialog
from metalstorm.ui.dialogs.update_dialog import UpdateDialog
from metalstorm.ui.views import (
    AnalyticsView,
    CareerCardsView,
    CompareView,
    FleetView,
    FullCatalogView,
)
from metalstorm.ui.widgets.animations import RadarWidget, ScanProgressBar
from metalstorm.ui.widgets.cards import KpiCard
from metalstorm.ui.widgets.table_items import SortableItem
from metalstorm.ui.workers import ApiWorker


class MetalstormTrackerWindow(QMainWindow):
    def __init__(
        self,
        client: Optional[MetalstormClient] = None,
        session_manager: Optional[SessionManager] = None,
    ) -> None:
        super().__init__()
        if session_manager is not None:
            self.session_manager = session_manager
        elif client is not None:
            self.session_manager = SessionManager(base_dir=client.session.session_path.parent)
        else:
            self.session_manager = SessionManager()

        if client is not None:
            self.client = client
            self.active_slot = self._slot_from_path(client.session.session_path)
        else:
            self.active_slot = self.session_manager.get_active_slot()
            self.client = MetalstormClient(session_path=self.session_manager.path_for_slot(self.active_slot))

        self.history_store = HistoryStore(
            history_path_for_slot(self.active_slot, self.session_manager.base_dir)
        )
        self.settings = SettingsStore(base_dir=self.session_manager.base_dir)

        self.accounts: Dict[str, AccountStats] = {}
        self.baselines: Dict[str, Dict[str, int]] = {}
        self._worker: Optional[ApiWorker] = None
        self._update_worker: Optional[ApiWorker] = None
        self._cleanup_worker: Optional[ApiWorker] = None
        self._is_fetching = False
        self._otp_dialog_open = False
        self._update_dialog_open = False
        self._base_status_text = "Ready."

        # Single-source-of-truth refresh guardrails (derived from last_refresh_unix per slot)
        self._auto_cycle_seconds = 300       # 5-minute auto-refresh interval
        self._manual_cooldown_duration = 180 # 3-minute global minimum between refreshes
        self._auto_remaining_seconds = self._compute_auto_remaining()
        self._manual_cooldown_seconds = self._compute_slot_cooldown_remaining()

        self.setWindowTitle(f"Metalstorm Live Hangar & Stats Tracker v{__version__}")
        saved_w = int(self.settings.get("window_width", 1320))
        saved_h = int(self.settings.get("window_height", 860))
        self.resize(max(900, saved_w), max(620, saved_h))
        if bool(self.settings.get("window_maximized", False)):
            self.setWindowState(self.windowState() | Qt.WindowState.WindowMaximized)

        self.session_tick_timer = QTimer(self)
        self.session_tick_timer.timeout.connect(self._on_one_second_tick)
        self.session_tick_timer.start(1000)

        self._status_revert_timer = QTimer(self)
        self._status_revert_timer.setSingleShot(True)
        self._status_revert_timer.timeout.connect(self._restore_base_status)

        self._build_ui()
        self._sync_auto_refresh_ui()
        self._sync_refresh_button()
        self._refresh_profile_combo()
        self._update_session_pill()

        QTimer.singleShot(150, self._startup_flow)
        QTimer.singleShot(600, self._check_for_updates_on_startup)
        QTimer.singleShot(1500, self._cleanup_old_versions_on_startup)

    @staticmethod
    def _slot_from_path(path) -> int:
        name = path.name.lower()
        if name == "session.json":
            return 0
        if name.startswith("session_") and name.endswith(".json"):
            try:
                return int(name[len("session_") : -len(".json")])
            except ValueError:
                pass
        return 0

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # ---- Top Header Bar ----
        header = QFrame()
        header.setObjectName("HeaderBar")
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(20, 12, 20, 12)
        h_layout.setSpacing(12)

        self.radar = RadarWidget(size=36)
        h_layout.addWidget(self.radar)

        title_col = QVBoxLayout()
        title_col.setSpacing(1)
        eyebrow = QLabel("METALSTORM TELEMETRY")
        eyebrow.setObjectName("Eyebrow")
        title_col.addWidget(eyebrow)

        title_lbl = QLabel("LIVE HANGAR")
        title_lbl.setObjectName("AppTitle")
        title_col.addWidget(title_lbl)
        h_layout.addLayout(title_col)

        self.pilot_badge = QLabel("NOT SIGNED IN")
        self.pilot_badge.setObjectName("PilotBadge")
        h_layout.addWidget(self.pilot_badge)

        self.profile_combo = QComboBox()
        self.profile_combo.setMinimumWidth(185)
        self.profile_combo.setToolTip("Switch between saved Metalstorm accounts")
        self.profile_combo.currentIndexChanged.connect(self._on_profile_changed)
        h_layout.addWidget(self.profile_combo)

        self.add_account_btn = QPushButton("+ Account")
        self.add_account_btn.setToolTip("Add and log into another Metalstorm account (creates session_1.json, etc.)")
        self.add_account_btn.clicked.connect(self._add_alt_account)
        h_layout.addWidget(self.add_account_btn)

        self.account_combo = QComboBox()
        self.account_combo.setVisible(False)
        self.account_combo.currentIndexChanged.connect(self._on_account_changed)
        h_layout.addWidget(self.account_combo)

        h_layout.addStretch()

        self.session_pill = QLabel("Not logged in")
        self.session_pill.setObjectName("SessionPillOffline")
        h_layout.addWidget(self.session_pill)

        self.auto_toggle_btn = QPushButton("Auto Refresh: OFF")
        self.auto_toggle_btn.setCheckable(True)
        self.auto_toggle_btn.setFixedHeight(34)
        self.auto_toggle_btn.setToolTip(
            "Automatically refreshes live stats every 5 minutes (saved per account; default OFF)."
        )
        self.auto_toggle_btn.clicked.connect(self._on_auto_toggle_clicked)
        h_layout.addWidget(self.auto_toggle_btn)

        self.auto_timer_pill = QLabel("↻ 05:00")
        self.auto_timer_pill.setObjectName("ChipAccent")
        self.auto_timer_pill.setFixedHeight(34)
        self.auto_timer_pill.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.auto_timer_pill.setToolTip("Next 5-minute auto-refresh rotation")
        self.auto_timer_pill.setVisible(False)
        h_layout.addWidget(self.auto_timer_pill)

        self.refresh_btn = QPushButton("Refresh Stats")
        self.refresh_btn.setObjectName("PrimaryButton")
        self.refresh_btn.setFixedHeight(34)
        self.refresh_btn.setToolTip("Fetch live stats immediately (3-minute cooldown between refreshes)")
        self.refresh_btn.clicked.connect(lambda: self.refresh_stats(from_auto_timer=False))
        h_layout.addWidget(self.refresh_btn)

        self.logout_btn = QPushButton("Sign Out")
        self.logout_btn.setObjectName("DangerButton")
        self.logout_btn.clicked.connect(self._sign_out)
        h_layout.addWidget(self.logout_btn)

        main_layout.addWidget(header)

        # ---- Animated HUD Scan Progress Bar ----
        self.scan_bar = ScanProgressBar()
        main_layout.addWidget(self.scan_bar)

        # ---- Main Content Area ----
        content = QWidget()
        c_layout = QVBoxLayout(content)
        c_layout.setContentsMargins(18, 14, 18, 12)
        c_layout.setSpacing(12)

        kpi_grid = QGridLayout()
        kpi_grid.setSpacing(10)
        self.kpi_trophies = KpiCard("Total Trophies")
        self.kpi_peak = KpiCard("Peak Trophies")
        self.kpi_matches = KpiCard("Total Matches")
        self.kpi_winrate = KpiCard("Overall Win Rate")
        self.kpi_aircraft = KpiCard("Fleet Unlocked")

        kpi_grid.addWidget(self.kpi_trophies, 0, 0)
        kpi_grid.addWidget(self.kpi_peak, 0, 1)
        kpi_grid.addWidget(self.kpi_matches, 0, 2)
        kpi_grid.addWidget(self.kpi_winrate, 0, 3)
        kpi_grid.addWidget(self.kpi_aircraft, 0, 4)
        c_layout.addLayout(kpi_grid)

        self.tabs = QTabWidget()
        c_layout.addWidget(self.tabs, stretch=1)

        self.fleet_view = FleetView(
            on_reset_baseline=self._reset_session_baseline,
            settings=self.settings,
        )
        self.catalog_view = FullCatalogView(settings=self.settings)
        self.career_cards_view = CareerCardsView(settings=self.settings)
        self.analytics_view = AnalyticsView(settings=self.settings)
        self.compare_view = CompareView(
            initial_plane_a=self.settings.get("compare_plane_a"),
            initial_plane_b=self.settings.get("compare_plane_b"),
            initial_level_a=int(self.settings.get("compare_level_a", 1)),
            initial_level_b=int(self.settings.get("compare_level_b", 1)),
            on_selection_changed=self._save_compare_selection,
            on_levels_changed=self._save_compare_levels,
        )

        self.tabs.addTab(self.fleet_view, "Your Fleet")
        self.tabs.addTab(self.catalog_view, f"All Aircraft ({len(AIRCRAFT_CATALOG)})")
        self.tabs.addTab(self.career_cards_view, "Career Cards")
        self.tabs.addTab(self.analytics_view, "History & Analytics")
        self.tabs.addTab(self.compare_view, "Compare")
        self.tabs.addTab(self._build_career_table_tab(), "All Stats (Table)")
        self.tabs.addTab(self._build_raw_tab(), "Raw JSON")

        saved_tab = int(self.settings.get("active_tab_index", 0))
        if 0 <= saved_tab < self.tabs.count():
            self.tabs.setCurrentIndex(saved_tab)
        self.tabs.currentChanged.connect(lambda idx: self.settings.set("active_tab_index", int(idx)))

        main_layout.addWidget(content, stretch=1)

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready.")

        self.about_btn = QPushButton("About")
        self.about_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.about_btn.setStyleSheet(
            "QPushButton { font-size: 11.5px; font-weight: 700; color: #c8dced;"
            "background-color: #0b1622; border: 1px solid #1e374d;"
            "border-radius: 4px; padding: 2px 10px; margin-right: 4px; }"
            "QPushButton:hover { color: #6ee2ff; border-color: #5ad9ff; background-color: #102436; }"
        )
        self.about_btn.clicked.connect(self._show_about_dialog)
        self.status_bar.addPermanentWidget(self.about_btn)

        self.version_label = QLabel(f"v{__version__}")
        self.version_label.setObjectName("Chip")
        self.version_label.setStyleSheet(
            "font-size: 11.5px; font-weight: 700; color: #7cd4f0;"
            "background-color: #0b1622; border: 1px solid #1e374d;"
            "border-radius: 4px; padding: 2px 8px; margin-right: 6px;"
        )
        self.status_bar.addPermanentWidget(self.version_label)

    def _build_career_table_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        self.career_filter = QLineEdit()
        self.career_filter.setPlaceholderText("Search any raw stat field...")
        self.career_filter.textChanged.connect(self._render_career_table)
        layout.addWidget(self.career_filter)

        self.career_table = QTableWidget()
        self.career_table.setColumnCount(2)
        self.career_table.setHorizontalHeaderLabels(["Stat / Field", "Value"])
        self.career_table.setAlternatingRowColors(True)
        self.career_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.career_table.setSortingEnabled(True)
        self.career_table.verticalHeader().setVisible(False)
        self.career_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.career_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.career_table, stretch=1)
        return tab

    def _build_raw_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        top = QHBoxLayout()
        hint = QLabel("Complete raw stats payload returned by playmetalstorm.com:")
        hint.setStyleSheet("color: #7fa3b5;")
        top.addWidget(hint)
        top.addStretch()
        copy_btn = QPushButton("Copy JSON")
        copy_btn.clicked.connect(self._copy_raw_json)
        top.addWidget(copy_btn)
        layout.addLayout(top)

        self.raw_text = QPlainTextEdit()
        self.raw_text.setReadOnly(True)
        layout.addWidget(self.raw_text, stretch=1)
        return tab

    # ------------------------------------------------------------------
    # Startup, Auth & Refresh Flow
    # ------------------------------------------------------------------

    def _startup_flow(self) -> None:
        # Load cached stats & last sync timestamp immediately if present
        cached = self.client.load_cached_stats()
        if cached:
            self._apply_loaded_accounts(cached, record_history=False)

        if self.client.has_active_session():
            # Respect persistent 3-minute cooldown across restarts to prevent refresh abuse
            self._manual_cooldown_seconds = self._compute_slot_cooldown_remaining()
            self._auto_remaining_seconds = self._compute_auto_remaining()
            self._sync_auto_refresh_ui()
            self._sync_refresh_button()
            if self._manual_cooldown_seconds <= 0 or not cached:
                self.refresh_stats(from_auto_timer=False, force=(not cached))
        else:
            self._prompt_otp_login(
                auto_send_otp=False,
                reason_text="Sign in with your Metalstorm email to load your live stats.",
            )

    def _cleanup_old_versions_on_startup(self) -> None:
        """Silently remove older MetalstormLiveTracker*.exe versions in the same folder."""
        self._cleanup_worker = ApiWorker(lambda: cleanup_old_executables(current_version=__version__), self)
        self._cleanup_worker.start()

    def _check_for_updates_on_startup(self) -> None:
        """Silently check GitHub Releases in the background on every launch."""
        self._update_worker = ApiWorker(lambda: check_for_update(__version__), self)
        self._update_worker.finished_ok.connect(self._on_update_check_finished)
        self._update_worker.start()

    def _on_update_check_finished(self, release: Optional[ReleaseInfo]) -> None:
        if release is None or self._update_dialog_open:
            return
        # If OTP login modal is currently open, wait briefly and retry showing update prompt
        if self._otp_dialog_open:
            QTimer.singleShot(1500, lambda: self._on_update_check_finished(release))
            return

        self._update_dialog_open = True
        try:
            dlg = UpdateDialog(release, current_version=__version__, parent=self)
            dlg.exec()
        finally:
            self._update_dialog_open = False

    def _update_session_pill(self) -> None:
        text = self.client.session_status_text()
        self.session_pill.setText(text)
        self.session_pill.setToolTip(self.client.session.status_tooltip())
        active = self.client.has_active_session()
        target_name = "SessionPillActive" if active else "SessionPillOffline"
        if self.session_pill.objectName() != target_name:
            self.session_pill.setObjectName(target_name)
            self.session_pill.style().unpolish(self.session_pill)
            self.session_pill.style().polish(self.session_pill)
        if not self._is_fetching:
            self.radar.set_mode("active" if active else "offline")

    def _set_base_status(self, message: str) -> None:
        self._base_status_text = message
        self._status_revert_timer.stop()
        self.status_bar.showMessage(message)

    def _show_transient_status(self, message: str, duration_ms: int = 3500) -> None:
        self.status_bar.showMessage(message)
        self._status_revert_timer.start(duration_ms)

    def _restore_base_status(self) -> None:
        self.status_bar.showMessage(self._base_status_text)

    def _auto_setting_key(self) -> str:
        return f"auto_refresh_enabled_slot_{self.active_slot}"

    def _last_refresh_key(self) -> str:
        return f"last_refresh_unix_slot_{self.active_slot}"

    def _seconds_since_last_refresh(self) -> Optional[float]:
        last_ts = self.settings.get(self._last_refresh_key(), 0)
        if not isinstance(last_ts, (int, float)) or last_ts <= 0:
            return None
        return max(0.0, time.time() - float(last_ts))

    def _compute_auto_remaining(self) -> int:
        elapsed = self._seconds_since_last_refresh()
        if elapsed is None:
            return self._auto_cycle_seconds
        return max(0, int(self._auto_cycle_seconds - elapsed))

    def _compute_slot_cooldown_remaining(self) -> int:
        elapsed = self._seconds_since_last_refresh()
        if elapsed is None:
            return 0
        return max(0, int(self._manual_cooldown_duration - elapsed))

    def is_auto_refresh_enabled(self) -> bool:
        return bool(self.settings.get(self._auto_setting_key(), False))

    def _on_auto_toggle_clicked(self) -> None:
        enabled = self.auto_toggle_btn.isChecked()
        self.settings.set(self._auto_setting_key(), enabled)
        self._auto_remaining_seconds = self._compute_auto_remaining()
        self._sync_auto_refresh_ui()
        if enabled:
            self._show_transient_status("Auto-refresh ON (refreshes every 5 minutes).")
            if self._auto_remaining_seconds <= 0 and self.client.has_active_session():
                self.refresh_stats(from_auto_timer=True)
        else:
            self._show_transient_status("Auto-refresh OFF (manual mode).")

    def _sync_auto_refresh_ui(self) -> None:
        enabled = self.is_auto_refresh_enabled()
        self.auto_toggle_btn.blockSignals(True)
        self.auto_toggle_btn.setChecked(enabled)
        self.auto_toggle_btn.setText("Auto Refresh: ON" if enabled else "Auto Refresh: OFF")
        self.auto_toggle_btn.setObjectName("PrimaryButton" if enabled else "")
        self.auto_toggle_btn.style().unpolish(self.auto_toggle_btn)
        self.auto_toggle_btn.style().polish(self.auto_toggle_btn)
        self.auto_toggle_btn.blockSignals(False)

        mins, secs = divmod(self._auto_remaining_seconds, 60)
        self.auto_timer_pill.setText(f"↻ {mins:02d}:{secs:02d}")
        self.auto_timer_pill.setVisible(enabled)

    def _sync_refresh_button(self) -> None:
        if self._is_fetching:
            self.refresh_btn.setEnabled(False)
            self.refresh_btn.setText("Refreshing...")
        elif self._manual_cooldown_seconds > 0:
            mins, secs = divmod(self._manual_cooldown_seconds, 60)
            self.refresh_btn.setEnabled(False)
            self.refresh_btn.setText(f"Refresh ({mins}:{secs:02d})")
        else:
            self.refresh_btn.setEnabled(True)
            self.refresh_btn.setText("Refresh Stats")

    def _on_one_second_tick(self) -> None:
        self._update_session_pill()

        # Single source of truth: compute both countdowns from last_refresh_unix
        self._manual_cooldown_seconds = self._compute_slot_cooldown_remaining()
        self._sync_refresh_button()

        self._auto_remaining_seconds = self._compute_auto_remaining()
        if self.is_auto_refresh_enabled():
            mins, secs = divmod(self._auto_remaining_seconds, 60)
            self.auto_timer_pill.setText(f"↻ {mins:02d}:{secs:02d}")
            if self._auto_remaining_seconds <= 0 and self.client.has_active_session():
                self.refresh_stats(from_auto_timer=True)

    def refresh_stats(self, from_auto_timer: bool = False, force: bool = False) -> None:
        """Refresh stats directly if session is active and cooldown elapsed; else prompt OTP."""
        if self._is_fetching or self._otp_dialog_open:
            return

        # Global 3-minute guardrail across startup, manual, and auto refreshes
        if not force and self._compute_slot_cooldown_remaining() > 0:
            self._manual_cooldown_seconds = self._compute_slot_cooldown_remaining()
            self._sync_refresh_button()
            return

        if not self.client.has_active_session():
            if from_auto_timer:
                self.settings.set(self._auto_setting_key(), False)
                self._sync_auto_refresh_ui()
            self._prompt_otp_login(
                auto_send_otp=bool(self.client.email),
                reason_text=(
                    "Your login session expired. We're sending a fresh OTP code to your email so you can log back in."
                    if self.client.email
                    else "Please sign in with your Metalstorm email to fetch your stats."
                ),
            )
            return

        self._is_fetching = True
        self.radar.set_mode("syncing")
        self.scan_bar.start()
        self._sync_refresh_button()
        self.status_bar.showMessage("Fetching live telemetry from playmetalstorm.com...")

        self._worker = ApiWorker(lambda: self.client.fetch_all_stats(bypass_cache=True), self)
        self._worker.finished_ok.connect(self._on_stats_fetched)
        self._worker.failed.connect(lambda exc: self._on_stats_failed(exc, from_auto_timer))
        self._worker.start()

    def _on_stats_fetched(self, accounts: Dict[str, AccountStats]) -> None:
        self._is_fetching = False
        self.scan_bar.stop()
        # Single timestamp updates both the 3m global cooldown and the 5m auto-refresh clock
        self.settings.set(self._last_refresh_key(), time.time())
        self._manual_cooldown_seconds = self._manual_cooldown_duration
        self._auto_remaining_seconds = self._auto_cycle_seconds
        self._sync_auto_refresh_ui()
        self._sync_refresh_button()
        self._apply_loaded_accounts(accounts, record_history=True)

    def _apply_loaded_accounts(self, accounts: Dict[str, AccountStats], record_history: bool = True) -> None:
        self.accounts = accounts
        self._refresh_profile_combo()
        self._update_session_pill()

        for acc_id, acc in accounts.items():
            if record_history:
                self.history_store.record(acc)
            bkey = f"{self.active_slot}:{acc_id}"
            if bkey not in self.baselines:
                self.baselines[bkey] = {
                    "trophies": acc.total_trophies,
                    "matches": acc.total_matches,
                    "wins": acc.total_wins,
                }

        self.account_combo.blockSignals(True)
        self.account_combo.clear()
        for acc_id, acc in accounts.items():
            self.account_combo.addItem(acc.display_callsign, acc_id)
        idx = self.account_combo.findData(self.client.selected_account_id)
        if idx >= 0:
            self.account_combo.setCurrentIndex(idx)
        self.account_combo.setVisible(len(accounts) > 1)
        self.account_combo.blockSignals(False)

        self._render_current_account()
        acc = self._current_account()
        if acc:
            synced_str = acc.fetched_at.strftime("%I:%M:%S %p").lstrip("0")
            self._set_base_status(
                f"SYNCED {synced_str}  |  "
                f"ENLISTED: {acc.creation_time}  |  LAST GAME SESSION: {acc.last_session_time}"
            )

    def _on_stats_failed(self, exc: Exception, from_auto_timer: bool) -> None:
        self._is_fetching = False
        self.scan_bar.stop()
        self._sync_refresh_button()
        self._update_session_pill()

        if isinstance(exc, AuthRequiredError):
            if from_auto_timer:
                self.settings.set(self._auto_setting_key(), False)
                self._sync_auto_refresh_ui()
            self._prompt_otp_login(
                auto_send_otp=bool(self.client.email),
                reason_text=(
                    "Your session expired. A new OTP code is being sent to your email — enter it below to refresh."
                    if self.client.email
                    else str(exc)
                ),
            )
            return

        self.status_bar.showMessage(f"Refresh error: {exc}")
        if not from_auto_timer:
            QMessageBox.warning(self, "Refresh Failed", str(exc))

    def _prompt_otp_login(self, auto_send_otp: bool, reason_text: str) -> None:
        if self._otp_dialog_open:
            return
        self._otp_dialog_open = True
        try:
            dlg = OtpLoginDialog(
                self.client,
                auto_send_otp=auto_send_otp,
                reason_text=reason_text,
                parent=self,
            )
            accepted = dlg.exec() == QDialog.DialogCode.Accepted
        finally:
            self._otp_dialog_open = False
            self._refresh_profile_combo()
            self._update_session_pill()

        if accepted:
            self.session_manager.set_active_slot(self.active_slot)
            self.refresh_stats(from_auto_timer=False, force=True)
        else:
            self.status_bar.showMessage("Login cancelled. Click 'Refresh Stats' when ready to sign in.")

    def _refresh_profile_combo(self) -> None:
        profiles = self.session_manager.list_profiles()
        self.profile_combo.blockSignals(True)
        self.profile_combo.clear()
        for prof in profiles:
            self.profile_combo.addItem(prof.display_label, prof.slot)
            idx = self.profile_combo.count() - 1
            tip = f"{prof.path.name}"
            if prof.email:
                tip = f"{prof.email}  ({prof.path.name})"
            self.profile_combo.setItemData(idx, tip, 3)  # Qt.ItemDataRole.ToolTipRole
        active_idx = self.profile_combo.findData(self.active_slot)
        if active_idx >= 0:
            self.profile_combo.setCurrentIndex(active_idx)
        self.profile_combo.blockSignals(False)

    def _on_profile_changed(self) -> None:
        slot = self.profile_combo.currentData()
        if slot is None or int(slot) == self.active_slot:
            return
        self.switch_to_slot(int(slot))

    def switch_to_slot(self, slot: int) -> None:
        """Switch the active session file to the given slot and refresh its stats."""
        if self._is_fetching:
            return
        self.active_slot = int(slot)
        self.session_manager.set_active_slot(self.active_slot)
        self.client.switch_session(self.session_manager.path_for_slot(self.active_slot))
        self.history_store = HistoryStore(
            history_path_for_slot(self.active_slot, self.session_manager.base_dir)
        )
        self.settings = SettingsStore(base_dir=self.session_manager.base_dir)
        self.accounts.clear()
        self._clear_displayed_data()
        self._manual_cooldown_seconds = self._compute_slot_cooldown_remaining()
        self._auto_remaining_seconds = self._compute_auto_remaining()
        self._sync_auto_refresh_ui()
        self._sync_refresh_button()
        self._refresh_profile_combo()
        self._update_session_pill()
        cached = self.client.load_cached_stats()
        if cached:
            self._apply_loaded_accounts(cached, record_history=False)
        self._show_transient_status(
            f"Switched to {self.session_manager.path_for_slot(self.active_slot).name}."
        )
        if self._manual_cooldown_seconds <= 0 or not cached:
            self.refresh_stats(from_auto_timer=False, force=(not cached))

    def _add_alt_account(self) -> None:
        """Prompt Email + OTP login to add a new alt account in session_1.json, session_2.json, etc."""
        if self._is_fetching or self._otp_dialog_open:
            return
        new_slot = self.session_manager.next_available_slot()
        new_path = self.session_manager.path_for_slot(new_slot)
        temp_client = MetalstormClient(session_path=new_path)

        self._otp_dialog_open = True
        try:
            dlg = OtpLoginDialog(
                temp_client,
                auto_send_otp=False,
                reason_text=(
                    f"Sign in to add a new Metalstorm account (will be saved to {new_path.name})."
                ),
                parent=self,
            )
            accepted = dlg.exec() == QDialog.DialogCode.Accepted
        finally:
            self._otp_dialog_open = False

        if accepted and temp_client.has_active_session():
            self.active_slot = new_slot
            self.session_manager.set_active_slot(new_slot)
            self.client.switch_session(new_path)
            self.history_store = HistoryStore(
                history_path_for_slot(new_slot, self.session_manager.base_dir)
            )
            self.accounts.clear()
            self._clear_displayed_data()
            self._refresh_profile_combo()
            self._update_session_pill()
            self.refresh_stats(from_auto_timer=False, force=True)
        else:
            # Clean up any partial file if the user cancelled before completing OTP
            if new_slot > 0 and new_path.exists() and not temp_client.has_active_session():
                try:
                    new_path.unlink()
                except OSError:
                    pass
            self._refresh_profile_combo()

    def _clear_displayed_data(self) -> None:
        self.pilot_badge.setText("NOT SIGNED IN")
        self.account_combo.setVisible(False)
        self.fleet_view.set_account(None)
        self.catalog_view.set_account(None)
        self.career_cards_view.set_account(None)
        self.analytics_view.set_data(self.history_store, None)
        self.compare_view.set_account(None)
        self.career_table.setRowCount(0)
        self.raw_text.clear()
        for card in (
            self.kpi_trophies,
            self.kpi_peak,
            self.kpi_matches,
            self.kpi_winrate,
            self.kpi_aircraft,
        ):
            card.set_data("—", "")

    def _sign_out(self) -> None:
        self.settings.set(self._auto_setting_key(), False)
        self._sync_auto_refresh_ui()

        slots = self.session_manager.list_slots()
        if len(slots) > 1:
            current_label = self.profile_combo.currentText()
            reply = QMessageBox.question(
                self,
                "Sign Out Account",
                f"Sign out and remove '{current_label}' ({self.client.session.session_path.name})?\n\n"
                "Your other saved accounts will remain signed in.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reply != QMessageBox.StandardButton.Yes:
                return
            next_slot = self.session_manager.delete_slot(self.active_slot)
            self.switch_to_slot(next_slot)
            return

        self.client.clear_tokens(keep_email=False)
        self.accounts.clear()
        self.baselines.clear()
        self._clear_displayed_data()
        self._sync_auto_refresh_ui()
        self._refresh_profile_combo()
        self._update_session_pill()
        self.status_bar.showMessage("Signed out.")
        self._prompt_otp_login(
            auto_send_otp=False,
            reason_text="You signed out. Enter your Metalstorm email to sign in again.",
        )

    # ------------------------------------------------------------------
    # Rendering Data
    # ------------------------------------------------------------------

    def _current_account(self) -> Optional[AccountStats]:
        acc_id = self.client.selected_account_id
        if acc_id and acc_id in self.accounts:
            return self.accounts[acc_id]
        if self.accounts:
            return next(iter(self.accounts.values()))
        return None

    def _on_account_changed(self) -> None:
        acc_id = self.account_combo.currentData()
        if acc_id:
            self.client.selected_account_id = acc_id
            self.client.save_session()
            self._render_current_account()

    def _reset_session_baseline(self) -> None:
        acc = self._current_account()
        if not acc:
            return
        bkey = f"{self.active_slot}:{acc.account_id}"
        self.baselines[bkey] = {
            "trophies": acc.total_trophies,
            "matches": acc.total_matches,
            "wins": acc.total_wins,
        }
        self._render_current_account()
        self._show_transient_status("Session delta baseline reset to current stats.")

    def _render_current_account(self) -> None:
        acc = self._current_account()
        if not acc:
            return

        guild_suffix = f"  •  {acc.guild_name}" if acc.guild_name else ""
        self.pilot_badge.setText(f"{acc.display_callsign}{guild_suffix}")

        bkey = f"{self.active_slot}:{acc.account_id}"
        base = self.baselines.get(bkey, {})
        d_trophies = acc.total_trophies - base.get("trophies", acc.total_trophies)
        d_matches = acc.total_matches - base.get("matches", acc.total_matches)
        d_wins = acc.total_wins - base.get("wins", acc.total_wins)

        self.kpi_trophies.animate_number(
            acc.total_trophies,
            lambda v: f"{int(round(v)):,}",
            self._format_delta(d_trophies, "this session"),
            d_trophies,
        )
        self.kpi_peak.animate_number(
            acc.total_peak_trophies,
            lambda v: f"{int(round(v)):,}",
            "Combined plane peaks",
            0,
        )
        self.kpi_matches.animate_number(
            acc.total_matches,
            lambda v: f"{int(round(v)):,}",
            self._format_delta(d_matches, "matches this session"),
            d_matches,
        )
        self.kpi_winrate.animate_number(
            acc.overall_win_rate_pct,
            lambda v: f"{v:.1f}%",
            f"{acc.total_wins:,} wins" + (f" (+{d_wins})" if d_wins > 0 else ""),
            d_wins,
        )
        self.kpi_aircraft.animate_number(
            len(acc.aircraft),
            lambda v: f"{int(round(v))} / {len(AIRCRAFT_CATALOG)}",
            "In hangar",
            0,
        )

        self.fleet_view.set_account(acc)
        self.catalog_view.set_account(acc)
        self.career_cards_view.set_account(acc)
        self.analytics_view.set_data(self.history_store, acc)
        self.compare_view.set_account(acc)
        self._render_career_table()
        self.raw_text.setPlainText(json.dumps(acc.raw_account_data, indent=2, default=str))

    def _render_career_table(self) -> None:
        acc = self._current_account()
        if not acc:
            return

        query = self.career_filter.text().strip().lower()
        entries = [
            (k, v)
            for k, v in sorted(acc.career_summary.items())
            if not query or query in k.lower() or query in str(v).lower()
        ]

        self.career_table.setSortingEnabled(False)
        self.career_table.setRowCount(len(entries))
        for r, (k, v) in enumerate(entries):
            self.career_table.setItem(r, 0, SortableItem(k, k.lower()))
            val_str = f"{v:,}" if isinstance(v, int) and not isinstance(v, bool) else str(v)
            self.career_table.setItem(r, 1, SortableItem(val_str, val_str.lower()))
        self.career_table.setSortingEnabled(True)

    def _save_compare_selection(self, fid_a: str, fid_b: str) -> None:
        self.settings.set("compare_plane_a", fid_a)
        self.settings.set("compare_plane_b", fid_b)

    def _save_compare_levels(self, lvl_a: int, lvl_b: int) -> None:
        self.settings.set("compare_level_a", int(lvl_a))
        self.settings.set("compare_level_b", int(lvl_b))

    def _show_about_dialog(self) -> None:
        dlg = AboutDialog(parent=self)
        dlg.exec()

    def _copy_raw_json(self) -> None:
        QApplication.clipboard().setText(self.raw_text.toPlainText())
        self._show_transient_status("Raw JSON copied to clipboard.", 3000)

    def closeEvent(self, event) -> None:
        self.settings.set("window_maximized", bool(self.isMaximized()))
        if not self.isMaximized():
            self.settings.set("window_width", int(self.width()))
            self.settings.set("window_height", int(self.height()))
        super().closeEvent(event)

    @staticmethod
    def _format_delta(delta: int, suffix: str) -> str:
        if delta > 0:
            return f"+{delta:,} {suffix}"
        if delta < 0:
            return f"{delta:,} {suffix}"
        return f"No change {suffix}"
