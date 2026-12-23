"""Unit and headless PyQt6 GUI tests for the Metalstorm Live Stats Tracker."""

from __future__ import annotations

import os
import tempfile
import time
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import MagicMock

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PyQt6.QtWidgets import QApplication

from metalstorm import __version__
from metalstorm.core import (
    AIRCRAFT_CATALOG,
    AuthRequiredError,
    DEFAULT_SESSION_PATH,
    HistoryStore,
    MetalstormClient,
    PILOT_RANKS,
    ReleaseInfo,
    SessionManager,
    SessionStore,
    TOTAL_XP_TO_AIR_MARSHAL,
    cleanup_old_executables,
    compute_pilot_rank_progress,
    download_release_exe,
    get_aircraft_info,
    get_all_aircraft,
    get_rank_for_level,
    get_rank_for_xp,
    history_path_for_slot,
    is_newer_version,
    level_multiplier,
    migrate_legacy_data_files,
    parse_level_from_status_description,
    parse_version,
    scaled_stat,
    session_path_for_slot,
)
from metalstorm.ui import DARK_QSS, MetalstormTrackerWindow
from metalstorm.ui.dialogs import AboutDialog, OtpLoginDialog, UpdateDialog
from metalstorm.ui.widgets.aircraft_art import load_plane_pixmap


class TestMetalstormApp(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setStyleSheet(DARK_QSS)

    def test_catalog_specs_and_highres_images(self) -> None:
        all_planes = get_all_aircraft()
        self.assertGreaterEqual(len(all_planes), 45)

        f22 = get_aircraft_info("family:f22a")
        self.assertEqual(f22.full_name, "F-22 Raptor")
        self.assertEqual(f22.role, "Heavy Fighter")
        self.assertEqual(f22.vehicle_config_id, "aircraft:f22")
        self.assertGreater(f22.health, 0)
        self.assertGreater(f22.top_speed_ab, 0)
        self.assertIsNotNone(f22.image_path)

        # Verify Qt loads the high-res .webp aircraft render cleanly
        pm = load_plane_pixmap(f22.image_path)
        self.assertIsNotNone(pm)
        self.assertFalse(pm.isNull())
        self.assertGreater(pm.width(), 100)

        with_images = [p for p in all_planes if p.image_path is not None]
        self.assertGreaterEqual(len(with_images), 46)

        yf23 = get_aircraft_info("family:yf23")
        self.assertEqual(yf23.full_name, "YF-23 Black Widow")
        self.assertEqual(yf23.role, "Interceptor")
        self.assertEqual(yf23.hangar_level, 19)
        self.assertFalse(hasattr(yf23, "upcoming"))
        self.assertEqual(yf23.health, 125)
        self.assertEqual(yf23.top_speed_ab, 1450)
        self.assertAlmostEqual(yf23.radar_range, 14.3)
        self.assertAlmostEqual(yf23.turn_rate, 30.9)
        self.assertEqual(yf23.weapons["cannons"][0]["maxDamage"], 245)
        self.assertEqual(len(yf23.weapons["missiles"]), 2)
        self.assertIsNotNone(yf23.image_path)
        yf23_pm = load_plane_pixmap(yf23.image_path)
        self.assertIsNotNone(yf23_pm)
        self.assertFalse(yf23_pm.isNull())

        unknown = get_aircraft_info("family:future-x99")
        self.assertEqual(unknown.name, "FUTURE X99")

        # Verify Metalstorm Level 1 -> Level 20 scaling (1.0x -> 2.0x)
        self.assertAlmostEqual(level_multiplier(1), 1.0)
        self.assertAlmostEqual(level_multiplier(20), 2.0)
        self.assertEqual(scaled_stat(100, 1), 100)
        self.assertEqual(scaled_stat(100, 20), 200)
        self.assertEqual(scaled_stat(135, 20), 270)

    def test_default_session_path_points_to_data_dir(self) -> None:
        project_root = Path(__file__).resolve().parents[1]
        self.assertEqual(DEFAULT_SESSION_PATH, project_root / "data" / "session.json")

    def test_legacy_data_migration_into_data_folder(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data_dir = root / "data"
            # Simulate an older version with JSON files sitting in the root folder
            (root / "session.json").write_text('{"email": "main@test.com"}', encoding="utf-8")
            (root / "session_1.json").write_text('{"email": "alt@test.com"}', encoding="utf-8")
            (root / "history.json").write_text('{"snapshots": []}', encoding="utf-8")
            (root / "active_session.json").write_text('{"active_slot": 1}', encoding="utf-8")
            # Unrelated JSON file should NOT be moved
            (root / "other.json").write_text('{"keep": true}', encoding="utf-8")

            moved = migrate_legacy_data_files(root, data_dir)
            self.assertEqual(
                set(moved),
                {"session.json", "session_1.json", "history.json", "active_session.json"},
            )
            self.assertTrue((data_dir / "session.json").exists())
            self.assertTrue((data_dir / "session_1.json").exists())
            self.assertTrue((data_dir / "history.json").exists())
            self.assertTrue((data_dir / "active_session.json").exists())
            self.assertFalse((root / "session.json").exists())
            self.assertTrue((root / "other.json").exists())

    def test_token_lifecycle_parsing_and_career_cards(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            session_file = Path(tmp) / "session.json"
            client = MetalstormClient(session_path=session_file)
            self.assertFalse(client.has_active_session())

            now_ms = int(time.time() * 1000)
            client.session.email = "pilot@test.com"
            client.session.access_token = "tok_live"
            client.session.access_expires_ms = now_ms + 3600_000
            client.session.refresh_token = "ref_live"
            client.session.refresh_expires_ms = now_ms + 86400_000
            client.save_session()

            self.assertEqual(client.ensure_valid_token(), "tok_live")

            reloaded = MetalstormClient(session_path=session_file)
            self.assertEqual(reloaded.email, "pilot@test.com")
            self.assertEqual(reloaded.ensure_valid_token(), "tok_live")

            reloaded.session.access_expires_ms = now_ms - 5000
            mock_resp = MagicMock()
            mock_resp.ok = True
            mock_resp.status_code = 200
            mock_resp.json.return_value = {
                "starToken": {"token": "tok_refreshed", "expiresAtUtcMillis": now_ms + 3600_000},
                "refreshToken": {"token": "ref_refreshed", "expiresAtUtcMillis": now_ms + 86400_000},
            }
            reloaded.http.post = MagicMock(return_value=mock_resp)
            self.assertEqual(reloaded.ensure_valid_token(), "tok_refreshed")

            reloaded.session.access_expires_ms = now_ms - 5000
            reloaded.session.refresh_expires_ms = now_ms - 5000
            with self.assertRaises(AuthRequiredError):
                reloaded.ensure_valid_token()

            # Verify CloudFront stale-cache bypass on manual/5m refresh + 60s cooldown
            reloaded.session.access_token = "tok_1"
            reloaded.session.access_expires_ms = now_ms + 3600_000
            reloaded.session.refresh_token = "ref_1"
            reloaded.session.refresh_expires_ms = now_ms + 86400_000
            reloaded.fetch_account_infos = MagicMock(return_value={})

            cached_resp = MagicMock()
            cached_resp.headers = {"X-Cache": "Hit from cloudfront", "Age": "45"}
            cached_resp.json.return_value = {"accounts": {"acc-123": {"equipment": {}, "accountDetails": {}, "playerData": {}}}}
            fresh_resp = MagicMock()
            fresh_resp.headers = {"X-Cache": "Miss from cloudfront", "Age": "0"}
            fresh_resp.json.return_value = {"accounts": {"acc-123": {"equipment": {}, "accountDetails": {}, "playerData": {}}}}

            # bypass_cache=False (30s / 60s) must NOT rotate token
            reloaded._authorized_request = MagicMock(return_value=cached_resp)
            reloaded.refresh_access_token = MagicMock(return_value="tok_2")
            reloaded.fetch_all_stats(bypass_cache=False)
            reloaded.refresh_access_token.assert_not_called()

            # bypass_cache=True (manual / 5m) rotates token once on stale CDN hit
            reloaded._authorized_request = MagicMock(side_effect=[cached_resp, fresh_resp])
            reloaded.fetch_all_stats(bypass_cache=True)
            self.assertEqual(reloaded.refresh_access_token.call_count, 1)

            # Immediate second call within 60s respects cooldown and does NOT rotate again
            reloaded._authorized_request = MagicMock(return_value=cached_resp)
            reloaded.fetch_all_stats(bypass_cache=True)
            self.assertEqual(reloaded.refresh_access_token.call_count, 1)

            sample_account_data = {
                "accountDetails": {
                    "accountId": "acc-123",
                    "creationTime": "2024-03-15T10:00:00Z",
                    "lastSessionStartTimeUnix": int(time.time()),
                },
                "equipment": {
                    "family:f22a": {
                        "planeLevel": 16,
                        "trophyCount": 820,
                        "highestTrophyCount": 850,
                        "unixTimeLastFlown": int(time.time()) - 120,
                        "recentGamesWon": [True, True, False, True, True],
                        "equippedActiveAbility": "flares",
                        "equippedModsBySlotIndex": {"1": "faster_flares", "2": "daredevil_turning"},
                        "modsAndAbilityLevels": {"faster_flares": 3, "daredevil_turning": 2},
                    },
                    "non_family_item": {"ignored": True},
                },
                "playerData": {
                    "hangarLevel": 18,
                    "hangarPoints": 75150,
                    "playerXp": 7670,
                    "careerCounters": {
                        "totalKills": 1450,
                        "countersByGameModeCategory": {
                            "mode:overall": {"pvpScore": 73000, "pvpMatchesPlayed": 100},
                            "mode:priorityTargetGameModeCategory": {"pvpScore": 42000, "pvpMatchesPlayed": 60},
                            "mode:airSuperiority": {"pvpScore": 31000, "pvpMatchesPlayed": 40},
                        },
                        "countersByVehicleConfig": {
                            "aircraft:f22": {
                                "pvpMatchesPlayed": 120,
                                "pvpMatchesWon": 84,
                                "pvpMvpCount": 21,
                                "kills": 420,
                            }
                        },
                    },
                },
            }
            sample_info = {
                "accountId": "acc-123",
                "playerInfo": {
                    "playerName": "Maverick",
                    "guildName": "Top Gun",
                    "guildTag": "TG",
                    "playerIconUrl": "",
                    "statusDescription": "Total Trophies: 820\nLevel: 31",
                },
            }

            parsed = reloaded.parse_account_stats("acc-123", sample_account_data, sample_info, datetime.now())
            self.assertEqual(parsed.display_callsign, "[TG] Maverick")
            self.assertEqual(parsed.total_trophies, 820)
            self.assertEqual(parsed.total_mvps, 21)
            self.assertEqual(parsed.hangar_level, 18)
            self.assertEqual(parsed.hangar_points, 75150)
            self.assertEqual(parsed.xp, 7670)
            self.assertEqual(parsed.pilot_level, 31)

            groups = parsed.grouped_career_cards()
            self.assertIn("Combat & Performance", groups)
            self.assertIn("Hangar & Progression", groups)
            self.assertIn("Pilot & Account", groups)
            self.assertIn("Priority Target Game Mode Category", groups)
            self.assertIn("Air Superiority", groups)
            self.assertIn("Overall", groups)
            keys = list(groups.keys())
            self.assertGreater(keys.index("Overall"), keys.index("Priority Target Game Mode Category"))
            self.assertGreater(keys.index("Overall"), keys.index("Air Superiority"))
            pt_dict = dict(groups["Priority Target Game Mode Category"])
            as_dict = dict(groups["Air Superiority"])
            self.assertEqual(pt_dict["PVP Score"], "42,000")
            self.assertEqual(as_dict["PVP Score"], "31,000")

            # Render into full window to exercise Fleet (List & Cards), Catalog, Career Cards, Analytics, Compare
            win = MetalstormTrackerWindow(client=reloaded)
            win.accounts = {"acc-123": parsed}
            win.client.selected_account_id = "acc-123"
            self.assertTrue(win.history_store.record(parsed))
            # Recording identical stats again should deduplicate
            self.assertFalse(win.history_store.record(parsed))
            win._render_current_account()
            self.assertEqual(win.tabs.count(), 7)
            self.assertGreaterEqual(win.minimumWidth(), 1180)
            self.assertGreaterEqual(win.minimumHeight(), 860)
            self.assertGreaterEqual(win.fleet_view.inspector.minimumWidth(), 440)
            win.fleet_view.set_view_mode("list")
            win.catalog_view.set_view_mode("list")
            self.assertEqual(win.settings.get("fleet_view_mode"), "list")
            self.assertEqual(win.settings.get("catalog_view_mode"), "list")
            win.fleet_view.set_view_mode("cards")
            win.catalog_view.set_view_mode("cards")
            self.assertEqual(win.settings.get("fleet_view_mode"), "cards")
            self.assertEqual(win.settings.get("catalog_view_mode"), "cards")
            win.compare_view._swap()
            self.assertEqual(win.settings.get("compare_plane_a"), "family:su57")
            self.assertEqual(win.settings.get("compare_plane_b"), "family:f22a")
            win.compare_view.col_a.set_level(20)
            win.compare_view.col_b.set_level(12)
            self.assertEqual(win.settings.get("compare_level_a"), 20)
            self.assertEqual(win.settings.get("compare_level_b"), 12)
            # Verify unified single-source-of-truth refresh model (3m global cooldown + 5m auto countdown)
            self.assertFalse(win.is_auto_refresh_enabled())
            win.settings.set(win._last_refresh_key(), time.time() - 60)  # 1m elapsed
            win._on_one_second_tick()
            # 2m left on 3m cooldown, 4m left on 5m auto countdown
            self.assertGreaterEqual(win._manual_cooldown_seconds, 118)
            self.assertLessEqual(win._manual_cooldown_seconds, 121)
            self.assertGreaterEqual(win._auto_remaining_seconds, 238)
            self.assertLessEqual(win._auto_remaining_seconds, 241)

            win.auto_toggle_btn.setChecked(True)
            win._on_auto_toggle_clicked()
            self.assertTrue(win.is_auto_refresh_enabled())
            self.assertEqual(win.auto_toggle_btn.text(), "Auto Refresh: ON")
            self.assertEqual(win.auto_timer_pill.height(), win.auto_toggle_btn.height())
            win.auto_toggle_btn.setChecked(False)
            win._on_auto_toggle_clicked()
            self.assertFalse(win.is_auto_refresh_enabled())
            self.assertEqual(win.auto_toggle_btn.text(), "Auto Refresh: OFF")

            # Verify tab index, filters, sorts, and analytics metric persist
            win.tabs.setCurrentIndex(3)
            self.assertEqual(win.settings.get("active_tab_index"), 3)
            win.fleet_view.sort_combo.setCurrentText("Win Rate")
            self.assertEqual(win.settings.get("fleet_sort_by"), "Win Rate")
            win.catalog_view.ownership_filter.setCurrentText("Owned Only")
            self.assertEqual(win.settings.get("catalog_ownership_filter"), "Owned Only")
            win.analytics_view.metric_combo.setCurrentText("Win Rate %")
            self.assertEqual(win.settings.get("analytics_metric"), "Win Rate %")
            win.analytics_view.set_range("30D")
            self.assertEqual(win.settings.get("analytics_range"), "30D")
            self.assertEqual(HistoryStore.MAX_SNAPSHOTS, 10_000)

            # Verify uniform zero-padded year + 12h timestamp formatting on snapshots
            from metalstorm.core.history import StatSnapshot

            am_snap = StatSnapshot("2026-04-05T07:09:03", "acc-123", "Mav", 500, 500, 50, 30, 5, 60.0, 4, 10, {})
            pm_snap = StatSnapshot("2026-12-20T19:05:00", "acc-123", "Mav", 500, 500, 50, 30, 5, 60.0, 4, 10, {})
            self.assertEqual(am_snap.short_time, "2026-04-05 07:09 AM")
            self.assertEqual(pm_snap.short_time, "2026-12-20 07:05 PM")

            # Verify range filtering (1D / 7D / 30D / 90D / All) with baseline snapshot
            now_dt = datetime.now()

            win.history_store.snapshots = [
                StatSnapshot((now_dt - timedelta(days=45)).isoformat(timespec="seconds"), "acc-123", "Mav", 500, 500, 50, 30, 5, 60.0, 4, 10, {}),
                StatSnapshot((now_dt - timedelta(days=10)).isoformat(timespec="seconds"), "acc-123", "Mav", 700, 700, 90, 60, 12, 66.7, 5, 12, {}),
                StatSnapshot((now_dt - timedelta(hours=3)).isoformat(timespec="seconds"), "acc-123", "Mav", 820, 850, 120, 84, 21, 70.0, 6, 18, {}),
            ]
            # 1D includes the 3h-ago snapshot + the 10d-ago preceding baseline = 2 snapshots
            self.assertEqual(len(win.history_store.for_account_in_range("acc-123", days=1, now=now_dt)), 2)
            # 30D includes 10d + 3h + 45d baseline = 3 snapshots
            self.assertEqual(len(win.history_store.for_account_in_range("acc-123", days=30, now=now_dt)), 3)
            # All returns all 3
            self.assertEqual(len(win.history_store.for_account_in_range("acc-123", days=None, now=now_dt)), 3)
            win.session_tick_timer.stop()
            win.career_cards_view._select_filter("Pilot Ranks")
            self.assertEqual(win.settings.get("career_active_filter"), "Pilot Ranks")
            win.career_cards_view._select_filter("ALL")
            win.fleet_view.inspector._art.repaint()
            win.catalog_view.inspector._art.repaint()
            win.analytics_view.chart.repaint()
            win.compare_view.col_a.repaint()
            win.compare_view.col_b.repaint()
            win.compare_view.radar_chart.repaint()
            win.close()

    def test_pilot_ranks_table_and_progression(self) -> None:
        self.assertEqual(len(PILOT_RANKS), 21)
        self.assertEqual(PILOT_RANKS[0].name, "Recruit")
        self.assertEqual(PILOT_RANKS[0].level_range_label, "Lv.1–9")
        self.assertEqual(PILOT_RANKS[0].xp_start, 0)
        self.assertEqual(PILOT_RANKS[0].xp_to_next, 1_185)
        self.assertEqual(PILOT_RANKS[-1].name, "Air Marshal")
        self.assertEqual(PILOT_RANKS[-1].level_range_label, "Lv.200+")
        self.assertEqual(PILOT_RANKS[-1].xp_start, TOTAL_XP_TO_AIR_MARSHAL)
        self.assertEqual(PILOT_RANKS[-1].total_to_200, 0)

        # Verify cumulative XP consistency across all 21 ranks
        for rank in PILOT_RANKS:
            self.assertEqual(rank.xp_start + rank.total_to_200, TOTAL_XP_TO_AIR_MARSHAL)

        self.assertEqual(parse_level_from_status_description("Total Trophies: 1113\nLevel: 8"), 8)
        self.assertIsNone(parse_level_from_status_description("No level here"))

        self.assertEqual(get_rank_for_xp(0).name, "Recruit")
        self.assertEqual(get_rank_for_xp(1_185).name, "Airman Basic")
        self.assertEqual(get_rank_for_xp(7_670).name, "Senior Airman")
        self.assertEqual(get_rank_for_xp(628_250).name, "Air Marshal")
        self.assertEqual(get_rank_for_level(1).name, "Recruit")
        self.assertEqual(get_rank_for_level(199).name, "5 Star General")
        self.assertEqual(get_rank_for_level(200).name, "Air Marshal")

        # Matching XP + statusDescription level uses exact level
        p1 = compute_pilot_rank_progress(xp=7_670, status_level=31)
        self.assertEqual(p1.rank.name, "Senior Airman")
        self.assertEqual(p1.next_rank.name, "Sergeant")
        self.assertEqual(p1.level, 31)
        self.assertFalse(p1.level_is_estimated)
        self.assertEqual(p1.xp_into_rank, 355)
        self.assertEqual(p1.xp_remaining_to_next, 6_395)

        # Inconsistent statusDescription level (e.g. hangar level 8 with 7,670 XP) estimates pilot level from XP
        p2 = compute_pilot_rank_progress(xp=7_670, status_level=8)
        self.assertEqual(p2.rank.name, "Senior Airman")
        self.assertEqual(p2.level, 30)
        self.assertTrue(p2.level_is_estimated)

        # Air Marshal max rank
        p_max = compute_pilot_rank_progress(xp=628_250 + 63_250, status_level=None)
        self.assertEqual(p_max.rank.name, "Air Marshal")
        self.assertIsNone(p_max.next_rank)
        self.assertEqual(p_max.level, 210)
        self.assertEqual(p_max.rank_progress_pct, 100.0)
        self.assertEqual(p_max.xp_remaining_to_air_marshal, 0)

    def test_otp_dialog_and_animations(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            client = MetalstormClient(session_path=Path(tmp) / "session.json")
            dlg = OtpLoginDialog(client, auto_send_otp=False)
            self.assertEqual(dlg.stack.currentIndex(), 0)
            self.assertGreaterEqual(dlg.minimumHeight(), 400)
            self.assertGreaterEqual(dlg.otp_input.minimumHeight(), 56)

            # Verify FormPipsWidget reverses newest-first API list so latest match is on the right
            from metalstorm.ui.widgets.aircraft_art import FormPipsWidget

            pips = FormPipsWidget([False, True, True, True])
            self.assertEqual(pips.chronological_games(), [True, True, True, False])
            for btn in (
                dlg.cancel_btn_1,
                dlg.send_otp_btn,
                dlg.change_email_btn,
                dlg.resend_btn,
                dlg.verify_btn,
            ):
                self.assertFalse(btn.autoDefault())
                self.assertFalse(btn.isDefault())
            dlg.close()

            win = MetalstormTrackerWindow(client=client)
            self.assertEqual(win.version_label.text(), f"v{__version__}")
            self.assertEqual(win.about_btn.text(), "About")
            about_dlg = AboutDialog(parent=win)
            about_dlg.close()
            win.radar.set_mode("syncing")
            win.radar.repaint()
            win.scan_bar.start()
            win.scan_bar.repaint()
            win.scan_bar.stop()
            win.kpi_trophies.animate_number(1250, lambda v: f"{int(round(v)):,}", "+25 this session", 25)
            win.close()

    def test_updater_version_comparison_download_and_dialog(self) -> None:
        self.assertEqual(parse_version("v1.2.0"), (1, 2, 0))
        self.assertTrue(is_newer_version("v1.2.0", "1.1.2"))
        self.assertFalse(is_newer_version("v1.2.0", "1.2.0"))
        self.assertFalse(is_newer_version("v1.1.9", "1.2.0"))

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            # Simulate an existing older .exe in the same directory
            old_exe = tmp_dir / "MetalstormLiveTracker_v1.1.2.exe"
            old_exe.write_bytes(b"OLD_EXE")

            release = ReleaseInfo(
                version="1.3.0",
                tag_name="v1.3.0",
                title="v1.3.0 — New Features",
                notes="- Added awesome stuff",
                html_url="https://github.com/AdhamElshabasy/metalstorm-stats-tracker/releases/tag/v1.3.0",
                asset_name="MetalstormLiveTracker_v1.3.0.exe",
                asset_download_url="https://example.com/MetalstormLiveTracker_v1.3.0.exe",
                asset_size_bytes=12,
            )

            # Mock streaming response
            from unittest.mock import patch

            fake_resp = MagicMock()
            fake_resp.headers = {"content-length": "12"}
            fake_resp.iter_content.return_value = [b"NEW_EXE", b"_DATA"]
            fake_resp.__enter__.return_value = fake_resp
            fake_resp.__exit__.return_value = None

            seen_progress = []
            with patch("metalstorm.core.updater.requests.get", return_value=fake_resp):
                saved = download_release_exe(
                    release,
                    dest_dir=tmp_dir,
                    progress_cb=lambda d, t: seen_progress.append((d, t)),
                )

            self.assertEqual(saved.name, "MetalstormLiveTracker_v1.3.0.exe")
            self.assertEqual(saved.read_bytes(), b"NEW_EXE_DATA")
            # Old exe must still be preserved!
            self.assertTrue(old_exe.exists())
            self.assertEqual(seen_progress[-1], (12, 12))

            # Headless UpdateDialog test (rendered Markdown + single Continue button)
            dlg = UpdateDialog(release, current_version="1.2.0", dest_dir=tmp_dir)
            self.assertFalse(dlg.progress_bar.isVisible())
            self.assertIn("Added awesome stuff", dlg.notes_box.toPlainText())
            dlg._on_progress(6, 12)
            self.assertEqual(dlg.progress_bar.value(), 50)
            dlg._on_download_complete(saved)
            self.assertTrue(dlg.should_terminate_app)
            self.assertEqual(dlg.continue_btn.text(), "Continue")
            self.assertIn("same folder", dlg.status_label.text().lower())
            # Prevent QApplication.quit() during test teardown
            dlg.should_terminate_app = False
            dlg.close()

            # Verify startup cleanup deletes ONLY older tracker exes
            legacy_exe = tmp_dir / "MetalstormLiveTracker.exe"
            legacy_exe.write_bytes(b"LEGACY")
            newer_exe = tmp_dir / "MetalstormLiveTracker_v2.0.0.exe"
            newer_exe.write_bytes(b"NEWER")
            other_exe = tmp_dir / "SomeOtherApp.exe"
            other_exe.write_bytes(b"OTHER")

            deleted = cleanup_old_executables(
                exe_dir=tmp_dir,
                current_exe=saved,
                current_version="1.3.0",
                retries=1,
            )
            self.assertEqual(
                set(deleted),
                {"MetalstormLiveTracker.exe", "MetalstormLiveTracker_v1.1.2.exe"},
            )
            self.assertFalse(legacy_exe.exists())
            self.assertFalse(old_exe.exists())
            self.assertTrue(saved.exists())
            self.assertTrue(newer_exe.exists())
            self.assertTrue(other_exe.exists())

    def test_multi_account_session_manager_and_switching(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            mgr = SessionManager(base_dir=base)
            self.assertEqual(session_path_for_slot(0, base), base / "session.json")
            self.assertEqual(session_path_for_slot(1, base), base / "session_1.json")
            self.assertEqual(session_path_for_slot(2, base), base / "session_2.json")

            # Empty directory -> next slot is 0 (session.json)
            self.assertEqual(mgr.next_available_slot(), 0)

            now_ms = int(time.time() * 1000)
            s0 = SessionStore(mgr.path_for_slot(0))
            s0.email = "main@test.com"
            s0.callsign = "[TG] Maverick"
            s0.access_token = "tok0"
            s0.access_expires_ms = now_ms + 3600_000
            s0.save()

            # Now slot 0 is taken -> next available slot is 1 (session_1.json)
            self.assertEqual(mgr.next_available_slot(), 1)

            s1 = SessionStore(mgr.path_for_slot(1))
            s1.email = "alt@test.com"
            s1.callsign = "Viper"
            s1.access_token = "tok1"
            s1.access_expires_ms = now_ms + 3600_000
            s1.save()

            self.assertEqual(mgr.list_slots(), [0, 1])
            self.assertEqual(mgr.next_available_slot(), 2)

            profiles = mgr.list_profiles()
            self.assertEqual(len(profiles), 2)
            self.assertEqual(profiles[0].display_label, "[TG] Maverick (Main)")
            self.assertEqual(profiles[1].display_label, "Viper (#1)")

            # Persist active slot across restarts
            mgr.set_active_slot(1)
            self.assertEqual(mgr.get_active_slot(), 1)

            # Test GUI profile combo & switching
            win = MetalstormTrackerWindow(session_manager=mgr)
            self.assertEqual(win.active_slot, 1)
            self.assertEqual(win.profile_combo.count(), 2)
            self.assertEqual(win.client.session.session_path, base / "session_1.json")

            # Switch back to slot 0 (session.json)
            win.client.session.access_expires_ms = 0  # avoid triggering network fetch
            win.client.session.refresh_expires_ms = 0
            win.active_slot = 0
            win.client.switch_session(mgr.path_for_slot(0))
            self.assertEqual(win.client.session.session_path, base / "session.json")
            self.assertEqual(win.client.email, "main@test.com")
            win.close()

            # Delete alt slot 1 -> slot 0 remains untouched
            next_slot = mgr.delete_slot(1)
            self.assertEqual(next_slot, 0)
            self.assertEqual(mgr.list_slots(), [0])
            self.assertTrue((base / "session.json").exists())
            self.assertFalse((base / "session_1.json").exists())

    def test_single_instance_guard_per_data_dir_and_handoff(self) -> None:
        from metalstorm.ui.single_instance import SingleInstanceGuard, release_active_instance_lock

        with tempfile.TemporaryDirectory() as tmp:
            dir_a = Path(tmp) / "folder_a" / "data"
            dir_b = Path(tmp) / "folder_b" / "data"

            primary = SingleInstanceGuard(dir_a)
            secondary = SingleInstanceGuard(dir_a)
            other_folder = SingleInstanceGuard(dir_b)
            try:
                # Primary acquires lock for folder_a
                self.assertTrue(primary.acquire(timeout_ms=50))
                activated = []
                self.assertTrue(primary.start_server(lambda: activated.append(True)))

                # Second instance in the same folder is blocked and notifies primary
                self.assertFalse(secondary.acquire(timeout_ms=50))
                self.assertTrue(secondary.notify_existing(timeout_ms=500))
                self.assertTrue(primary._server.waitForNewConnection(500))
                primary._handle_connection()
                self.assertTrue(len(activated) >= 1)

                # Separate folder is allowed independently
                self.assertTrue(other_folder.acquire(timeout_ms=50))
                other_folder.release()

                # Releasing the active lock (as updater Continue does) lets a new instance acquire immediately
                release_active_instance_lock()
                replacement = SingleInstanceGuard(dir_a)
                try:
                    self.assertTrue(replacement.acquire(timeout_ms=50))
                finally:
                    replacement.release()
            finally:
                secondary.release()
                primary.release()
                other_folder.release()


if __name__ == "__main__":
    unittest.main()
