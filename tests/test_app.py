"""Unit and headless PyQt6 GUI tests for the Metalstorm Live Stats Tracker."""

from __future__ import annotations

import os
import tempfile
import time
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PyQt6.QtWidgets import QApplication

from metalstorm import __version__
from metalstorm.core import (
    AIRCRAFT_CATALOG,
    AuthRequiredError,
    DEFAULT_SESSION_PATH,
    MetalstormClient,
    ReleaseInfo,
    download_release_exe,
    get_aircraft_info,
    get_all_aircraft,
    is_newer_version,
    parse_version,
)
from metalstorm.ui import DARK_QSS, MetalstormTrackerWindow
from metalstorm.ui.dialogs import OtpLoginDialog, UpdateDialog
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
        self.assertGreaterEqual(len(with_images), 45)

        unknown = get_aircraft_info("family:future-x99")
        self.assertEqual(unknown.name, "FUTURE X99")

    def test_default_session_path_points_to_project_root(self) -> None:
        project_root = Path(__file__).resolve().parents[1]
        self.assertEqual(DEFAULT_SESSION_PATH, project_root / "session.json")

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
                    "xp": 5260,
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
                                "pvpMatchesMvp": 21,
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
                },
            }

            parsed = reloaded.parse_account_stats("acc-123", sample_account_data, sample_info, datetime.now())
            self.assertEqual(parsed.display_callsign, "[TG] Maverick")
            self.assertEqual(parsed.total_trophies, 820)
            self.assertEqual(parsed.total_mvps, 21)
            self.assertEqual(parsed.hangar_level, 18)
            self.assertEqual(parsed.hangar_points, 75150)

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

            # Render into full window to exercise Fleet, Catalog, Career Cards, and Inspector
            win = MetalstormTrackerWindow(client=reloaded)
            win.accounts = {"acc-123": parsed}
            win.client.selected_account_id = "acc-123"
            win._render_current_account()
            self.assertEqual(win.tabs.count(), 5)
            win.fleet_view.inspector._art.repaint()
            win.catalog_view.inspector._art.repaint()
            win.close()

    def test_otp_dialog_and_animations(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            client = MetalstormClient(session_path=Path(tmp) / "session.json")
            dlg = OtpLoginDialog(client, auto_send_otp=False)
            self.assertEqual(dlg.stack.currentIndex(), 0)
            self.assertGreaterEqual(dlg.otp_input.minimumHeight(), 56)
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

            # Headless UpdateDialog test
            dlg = UpdateDialog(release, current_version="1.2.0", dest_dir=tmp_dir)
            self.assertFalse(dlg.progress_bar.isVisible())
            dlg._on_progress(6, 12)
            self.assertEqual(dlg.progress_bar.value(), 50)
            dlg._on_download_complete(saved)
            self.assertTrue(dlg.should_terminate_app)
            self.assertIn("delete the old version", dlg.status_label.text().lower())
            # Prevent QApplication.quit() during test teardown
            dlg.should_terminate_app = False
            dlg.close()


if __name__ == "__main__":
    unittest.main()
