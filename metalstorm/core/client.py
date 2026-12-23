"""Metalstorm (playmetalstorm.com) authentication and stats API client."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import time
from typing import Any, Dict, List, Optional, Tuple

import requests

from metalstorm.core.catalog import get_aircraft_info
from metalstorm.core.models import (
    AccountStats,
    AircraftStat,
    AuthRequiredError,
    MetalstormAPIError,
)
from metalstorm.core.ranks import parse_level_from_status_description
from metalstorm.core.session import DEFAULT_SESSION_PATH, SessionStore, now_ms

BASE_URL = "https://playmetalstorm.com"


def _format_timestamp(val: Any) -> str:
    if val is None or val == "":
        return "—"
    if isinstance(val, (int, float)):
        try:
            ts = val / 1000.0 if val > 1e12 else float(val)
            dt = datetime.fromtimestamp(ts, tz=timezone.utc).astimezone()
            return dt.strftime("%Y-%m-%d ") + dt.strftime("%I:%M %p").lstrip("0")
        except (ValueError, OSError, OverflowError):
            return str(val)
    text = str(val)
    try:
        dt = datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone()
        return dt.strftime("%Y-%m-%d ") + dt.strftime("%I:%M %p").lstrip("0")
    except ValueError:
        return text


class MetalstormClient:
    """Handles Starform ID Email+OTP authentication, token refresh, and stats fetching."""

    CACHE_BYPASS_COOLDOWN_SECONDS = 15

    def __init__(self, session_path: Path = DEFAULT_SESSION_PATH) -> None:
        self.session = SessionStore(session_path=session_path)
        self._last_cache_bypass_ts: float = 0.0
        self.http = requests.Session()
        self.http.headers.update(
            {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/131.0.0.0 Safari/537.36"
                ),
                "Accept": "application/json, text/plain, */*",
                "Origin": BASE_URL,
                "Referer": f"{BASE_URL}/stats/",
            }
        )

    # Convenience proxies to SessionStore
    @property
    def email(self) -> str:
        return self.session.email

    @email.setter
    def email(self, value: str) -> None:
        self.session.email = value

    @property
    def selected_account_id(self) -> Optional[str]:
        return self.session.selected_account_id

    @selected_account_id.setter
    def selected_account_id(self, value: Optional[str]) -> None:
        self.session.selected_account_id = value

    def save_session(self) -> None:
        self.session.save()

    def switch_session(self, session_path: Path) -> None:
        """Switch this client to a different account session file."""
        self.session = SessionStore(session_path=session_path)

    def clear_tokens(self, keep_email: bool = True) -> None:
        self.session.clear_tokens(keep_email=keep_email)

    def has_active_session(self) -> bool:
        return self.session.has_active_session()

    def session_status_text(self) -> str:
        return self.session.status_text()

    # ------------------------------------------------------------------
    # Authentication (Email + OTP + Refresh)
    # ------------------------------------------------------------------

    def request_otp(self, email: str) -> None:
        """Ask playmetalstorm.com to email a one-time verification code."""
        cleaned = email.strip().lower()
        if not cleaned or "@" not in cleaned:
            raise MetalstormAPIError("Please enter a valid email address.")

        try:
            resp = self.http.post(
                f"{BASE_URL}/token/email",
                json={"email": cleaned},
                timeout=20,
            )
        except requests.RequestException as exc:
            raise MetalstormAPIError(f"Network error requesting OTP: {exc}") from exc

        if not resp.ok:
            detail = self._extract_error_detail(resp)
            raise MetalstormAPIError(
                f"Failed to send OTP code (HTTP {resp.status_code}){detail}"
            )

        self.session.email = cleaned
        self.session.save()

    def verify_otp(self, email: str, pin: str) -> None:
        """Validate the OTP pin and store the returned access & refresh tokens."""
        cleaned_email = email.strip().lower()
        cleaned_pin = pin.strip()
        if not cleaned_pin:
            raise MetalstormAPIError("Please enter the OTP code from your email.")

        try:
            resp = self.http.post(
                f"{BASE_URL}/token/email/validate-with-refresh",
                json={"email": cleaned_email, "pin": cleaned_pin},
                timeout=20,
            )
        except requests.RequestException as exc:
            raise MetalstormAPIError(f"Network error validating OTP: {exc}") from exc

        if resp.status_code in (400, 401, 403):
            detail = self._extract_error_detail(resp)
            raise MetalstormAPIError(
                f"Invalid or expired OTP code (HTTP {resp.status_code}){detail}"
            )
        if not resp.ok:
            detail = self._extract_error_detail(resp)
            raise MetalstormAPIError(
                f"OTP verification failed (HTTP {resp.status_code}){detail}"
            )

        data = resp.json()
        star = data.get("starToken") or {}
        refresh = data.get("refreshToken") or {}

        token = star.get("token") or data.get("token")
        expires = int(star.get("expiresAtUtcMillis") or data.get("expiresAtUtcMillis") or 0)
        if not token:
            raise MetalstormAPIError("Login succeeded, but no access token was returned.")

        self.session.email = cleaned_email
        self.session.access_token = token
        self.session.access_expires_ms = expires or (now_ms() + 3600 * 1000)
        self.session.refresh_token = refresh.get("token")
        self.session.refresh_expires_ms = int(refresh.get("expiresAtUtcMillis") or 0)
        self.session.save()

    def refresh_access_token(self) -> str:
        """Silently refresh the access token using the saved refresh token."""
        s = self.session
        if not (s.email and s.access_token and s.refresh_token):
            s.clear_tokens(keep_email=True)
            raise AuthRequiredError("No saved session found. OTP login required.")

        if not s.is_refresh_token_valid():
            s.clear_tokens(keep_email=True)
            raise AuthRequiredError("Session expired. OTP login required.")

        try:
            resp = self.http.post(
                f"{BASE_URL}/token/refresh",
                json={
                    "email": s.email.lower(),
                    "starToken": s.access_token,
                    "refreshToken": s.refresh_token,
                },
                timeout=20,
            )
        except requests.RequestException as exc:
            raise MetalstormAPIError(f"Network error refreshing session: {exc}") from exc

        if resp.status_code in (401, 403):
            s.clear_tokens(keep_email=True)
            raise AuthRequiredError("Session expired on server. OTP login required.")
        if not resp.ok:
            detail = self._extract_error_detail(resp)
            raise MetalstormAPIError(
                f"Failed to refresh session (HTTP {resp.status_code}){detail}"
            )

        data = resp.json()
        star = data.get("starToken") or {}
        refresh = data.get("refreshToken") or {}
        if not star.get("token"):
            s.clear_tokens(keep_email=True)
            raise AuthRequiredError("Invalid refresh response. OTP login required.")

        s.access_token = star["token"]
        s.access_expires_ms = int(star.get("expiresAtUtcMillis") or (now_ms() + 3600 * 1000))
        if refresh.get("token"):
            s.refresh_token = refresh["token"]
            s.refresh_expires_ms = int(refresh.get("expiresAtUtcMillis") or s.refresh_expires_ms)
        s.save()
        return s.access_token

    def ensure_valid_token(self) -> str:
        """Return a valid access token, refreshing silently if needed, or raise AuthRequiredError."""
        if self.session.is_access_token_valid():
            return self.session.access_token  # type: ignore[return-value]
        if self.session.is_refresh_token_valid():
            return self.refresh_access_token()
        raise AuthRequiredError("Session is not active. OTP login required.")

    # ------------------------------------------------------------------
    # Data fetching (Accounts + All Stats)
    # ------------------------------------------------------------------

    def _authorized_request(self, method: str, path: str, **kwargs: Any) -> requests.Response:
        token = self.ensure_valid_token()
        headers = dict(kwargs.pop("headers", None) or {})
        headers["Authorization"] = f"startoken {token}"

        try:
            resp = self.http.request(method, f"{BASE_URL}{path}", headers=headers, timeout=25, **kwargs)
        except requests.RequestException as exc:
            raise MetalstormAPIError(f"Network error calling {path}: {exc}") from exc

        if resp.status_code in (401, 403):
            if self.session.is_refresh_token_valid():
                token = self.refresh_access_token()
                headers["Authorization"] = f"startoken {token}"
                try:
                    resp = self.http.request(
                        method, f"{BASE_URL}{path}", headers=headers, timeout=25, **kwargs
                    )
                except requests.RequestException as exc:
                    raise MetalstormAPIError(f"Network error calling {path}: {exc}") from exc

            if resp.status_code in (401, 403):
                self.session.clear_tokens(keep_email=True)
                raise AuthRequiredError("Your login session expired. Please enter a new OTP.")

        if not resp.ok:
            detail = self._extract_error_detail(resp)
            raise MetalstormAPIError(f"Server returned HTTP {resp.status_code} for {path}{detail}")

        return resp

    def fetch_account_infos(self) -> Dict[str, Dict[str, Any]]:
        """Fetch pilot profile info (callsign, squadron, icon) for all accounts on this email."""
        payload = {
            "path": "/connect-action",
            "data": {
                "clientPlatformString": "browser",
                "connectAction": {
                    "_t": "platform.shared.connectactions.GetAccountInfosConnectAction",
                    "appId": "aircombat",
                    "clientLanguage": "en-US",
                },
                "shouldUpdateUser": True,
                "authToken": {
                    "deviceIdentifier": self.session.browser_id,
                },
            },
        }
        try:
            resp = self._authorized_request("POST", "/forward-instance-request", json=payload)
            body = resp.json()
            result = (body.get("success") or {}).get("connect-action-result") or {}
            infos = result.get("accountInfos") or []
            return {
                str(item.get("accountId")): item
                for item in infos
                if isinstance(item, dict) and item.get("accountId")
            }
        except AuthRequiredError:
            raise
        except Exception:
            return {}

    def fetch_all_stats(self, bypass_cache: bool = False) -> Dict[str, AccountStats]:
        """Fetch all player and aircraft stats for every Metalstorm account under this login.

        When bypass_cache=True (used on startup, manual Refresh, and 5m auto-refresh),
        if CloudFront returns a cached response (X-Cache: Hit, Age > 15s) and a valid
        refresh token exists, silently rotates the access token and re-fetches live stats.
        """
        account_infos = self.fetch_account_infos()
        resp = self._authorized_request("GET", "/stats/users/my")

        if bypass_cache and self._is_stale_cdn_hit(resp):
            now_mono = time.monotonic()
            if (
                self.session.is_refresh_token_valid()
                and (now_mono - self._last_cache_bypass_ts) >= self.CACHE_BYPASS_COOLDOWN_SECONDS
            ):
                try:
                    self.refresh_access_token()
                    self._last_cache_bypass_ts = now_mono
                    resp = self._authorized_request("GET", "/stats/users/my")
                except Exception:
                    pass

        body = resp.json()
        accounts_raw = body.get("accounts") or {}
        if not isinstance(accounts_raw, dict) or not accounts_raw:
            raise MetalstormAPIError("No Metalstorm account stats were found for this email.")

        fetched_at = datetime.now()
        parsed = self._parse_all_accounts(accounts_raw, account_infos, fetched_at)
        self._save_local_cache(accounts_raw, account_infos, fetched_at)
        return parsed

    def load_cached_stats(self) -> Optional[Dict[str, AccountStats]]:
        """Load the last locally cached stats payload for this session slot, if available."""
        cache_path = self._cache_path()
        if not cache_path.exists():
            return None
        try:
            payload = json.loads(cache_path.read_text(encoding="utf-8"))
            accounts_raw = payload.get("accounts") or {}
            account_infos = payload.get("account_infos") or {}
            ts_str = payload.get("fetched_at")
            fetched_at = datetime.fromisoformat(ts_str) if ts_str else datetime.now()
            if not isinstance(accounts_raw, dict) or not accounts_raw:
                return None
            return self._parse_all_accounts(accounts_raw, account_infos, fetched_at, update_session=False)
        except Exception:
            return None

    def _cache_path(self) -> Path:
        stem = self.session.session_path.stem  # session or session_1
        suffix = stem[len("session") :]
        return self.session.session_path.parent / f"cache{suffix}.json"

    def _save_local_cache(
        self,
        accounts_raw: Dict[str, Any],
        account_infos: Dict[str, Dict[str, Any]],
        fetched_at: datetime,
    ) -> None:
        try:
            payload = {
                "fetched_at": fetched_at.isoformat(timespec="seconds"),
                "account_infos": account_infos,
                "accounts": accounts_raw,
            }
            self._cache_path().write_text(json.dumps(payload), encoding="utf-8")
        except Exception:
            pass

    def _parse_all_accounts(
        self,
        accounts_raw: Dict[str, Any],
        account_infos: Dict[str, Dict[str, Any]],
        fetched_at: datetime,
        update_session: bool = True,
    ) -> Dict[str, AccountStats]:
        parsed: Dict[str, AccountStats] = {}
        for account_id, acc_data in accounts_raw.items():
            if not isinstance(acc_data, dict):
                continue
            info = account_infos.get(account_id) or {}
            parsed[account_id] = self.parse_account_stats(account_id, acc_data, info, fetched_at)

        if update_session:
            if self.session.selected_account_id not in parsed and parsed:
                self.session.selected_account_id = next(iter(parsed.keys()))

            active_acc = parsed.get(self.session.selected_account_id or "")
            if active_acc and active_acc.display_callsign:
                self.session.callsign = active_acc.display_callsign
            self.session.save()

        return parsed

    def parse_account_stats(
        self,
        account_id: str,
        acc_data: Dict[str, Any],
        account_info: Dict[str, Any],
        fetched_at: datetime,
    ) -> AccountStats:
        player_info = account_info.get("playerInfo") or {}
        account_details = acc_data.get("accountDetails") or {}
        player_data = acc_data.get("playerData") or {}
        career_counters = player_data.get("careerCounters") or {}
        counters_by_vehicle = career_counters.get("countersByVehicleConfig") or {}
        equipment = acc_data.get("equipment") or {}

        aircraft_list: List[AircraftStat] = []
        for family_id, eq in equipment.items():
            if not str(family_id).startswith("family:") or not isinstance(eq, dict):
                continue

            plane_info = get_aircraft_info(family_id)
            vehicle_counters: Dict[str, Any] = {}
            if plane_info.vehicle_config_id and plane_info.vehicle_config_id in counters_by_vehicle:
                raw_vc = counters_by_vehicle[plane_info.vehicle_config_id]
                if isinstance(raw_vc, dict):
                    vehicle_counters = raw_vc

            mods_and_levels = eq.get("modsAndAbilityLevels") or {}
            equipped_by_slot = eq.get("equippedModsBySlotIndex") or {}
            equipped_mods: List[Tuple[str, int]] = []
            for slot_key in ("1", "2", 1, 2):
                mod_name = equipped_by_slot.get(slot_key)
                if mod_name:
                    mod_level = int(mods_and_levels.get(mod_name) or 0)
                    if (mod_name, mod_level) not in equipped_mods:
                        equipped_mods.append((str(mod_name), mod_level))

            recent = eq.get("recentGamesWon")
            if not isinstance(recent, list):
                recent = []

            extra_vc = {
                k: v
                for k, v in vehicle_counters.items()
                if k not in ("pvpMatchesPlayed", "pvpMatchesWon", "pvpMvpCount", "pvpMatchesMvp", "mvpCount", "mvps")
            }

            mvps_val = int(
                vehicle_counters.get("pvpMvpCount")
                or vehicle_counters.get("pvpMatchesMvp")
                or vehicle_counters.get("mvpCount")
                or vehicle_counters.get("mvps")
                or 0
            )

            aircraft_list.append(
                AircraftStat(
                    family_id=family_id,
                    info=plane_info,
                    plane_level=int(eq.get("planeLevel") or 0),
                    trophy_count=int(eq.get("trophyCount") or 0),
                    highest_trophy_count=int(eq.get("highestTrophyCount") or 0),
                    matches_played=int(vehicle_counters.get("pvpMatchesPlayed") or 0),
                    matches_won=int(vehicle_counters.get("pvpMatchesWon") or 0),
                    mvps=mvps_val,
                    recent_games_won=[bool(x) for x in recent],
                    unix_time_last_flown=eq.get("unixTimeLastFlown"),
                    equipped_active_ability=eq.get("equippedActiveAbility"),
                    equipped_passive_ability=eq.get("equippedPassiveAbility"),
                    equipped_mods=equipped_mods,
                    extra_vehicle_counters=extra_vc,
                )
            )

        aircraft_list.sort(key=lambda a: (a.trophy_count, a.matches_played), reverse=True)

        career_summary: Dict[str, Any] = {}
        self._collect_scalars(account_details, "Account", career_summary)
        self._collect_scalars(player_info, "Profile", career_summary)
        for key, val in player_data.items():
            if key == "careerCounters":
                continue
            if isinstance(val, (str, int, float, bool)) or val is None:
                career_summary[f"PlayerData.{key}"] = val
            elif isinstance(val, dict):
                self._collect_scalars(val, f"PlayerData.{key}", career_summary, max_depth=2)
        for key, val in career_counters.items():
            if key == "countersByVehicleConfig":
                continue
            if isinstance(val, (str, int, float, bool)) or val is None:
                career_summary[f"Career.{key}"] = val
            elif isinstance(val, dict):
                self._collect_scalars(val, f"Career.{key}", career_summary, max_depth=3)

        aggregated_vehicle_extras: Dict[str, float] = {}
        for plane in aircraft_list:
            for k, v in plane.extra_vehicle_counters.items():
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    aggregated_vehicle_extras[k] = aggregated_vehicle_extras.get(k, 0) + v
        for k, v in sorted(aggregated_vehicle_extras.items()):
            career_summary[f"Total.{k}"] = int(v) if float(v).is_integer() else round(v, 2)

        # Detect optional progression fields (hangarLevel, hangarPoints, playerXp, statusDescription level, equipped aircraft)
        hangar_level = player_info.get("hangarLevel") or player_data.get("hangarLevel")
        hangar_points = player_data.get("hangarPoints") or career_counters.get("hangarPoints")
        xp_val = next(
            (
                v
                for v in (
                    player_data.get("playerXp"),
                    player_data.get("xp"),
                    player_data.get("pilotXp"),
                    career_counters.get("xp"),
                )
                if v is not None
            ),
            None,
        )
        pilot_level = parse_level_from_status_description(player_info.get("statusDescription"))
        equipped_family = (
            player_data.get("selectedPlaneFamily")
            or player_data.get("equippedPlaneFamily")
            or player_data.get("activePlaneFamily")
        )
        if not equipped_family and aircraft_list:
            most_recent = max(aircraft_list, key=lambda a: a.unix_time_last_flown or 0)
            if most_recent.unix_time_last_flown:
                equipped_family = most_recent.family_id

        return AccountStats(
            account_id=account_id,
            player_name=str(player_info.get("playerName") or ""),
            guild_name=str(player_info.get("guildName") or ""),
            guild_tag=str(player_info.get("guildTag") or ""),
            player_icon_url=str(player_info.get("playerIconUrl") or ""),
            creation_time=_format_timestamp(account_details.get("creationTime")),
            last_session_time=_format_timestamp(account_details.get("lastSessionStartTimeUnix")),
            aircraft=aircraft_list,
            career_summary=career_summary,
            raw_account_data=acc_data,
            fetched_at=fetched_at,
            hangar_level=int(hangar_level) if hangar_level is not None else None,
            hangar_points=int(hangar_points) if hangar_points is not None else None,
            xp=int(xp_val) if xp_val is not None else None,
            pilot_level=pilot_level,
            equipped_family_id=str(equipped_family) if equipped_family else None,
        )

    @staticmethod
    def _is_stale_cdn_hit(resp: requests.Response) -> bool:
        """Return True if CloudFront served a cached response older than 15 seconds."""
        x_cache = str(resp.headers.get("X-Cache") or "").lower()
        if "hit" not in x_cache:
            return False
        try:
            age = int(resp.headers.get("Age") or 0)
        except ValueError:
            age = 0
        return age > 15

    @staticmethod
    def _collect_scalars(
        obj: Dict[str, Any],
        prefix: str,
        target: Dict[str, Any],
        max_depth: int = 2,
    ) -> None:
        if not isinstance(obj, dict) or max_depth < 0:
            return
        for k, v in obj.items():
            full_key = f"{prefix}.{k}"
            if isinstance(v, (str, int, float, bool)):
                target[full_key] = v
            elif isinstance(v, dict) and max_depth > 0:
                MetalstormClient._collect_scalars(v, full_key, target, max_depth - 1)

    @staticmethod
    def _extract_error_detail(resp: requests.Response) -> str:
        try:
            body = resp.json()
            if isinstance(body, dict):
                msg = body.get("message") or body.get("error") or body.get("detail")
                if msg:
                    return f": {msg}"
        except Exception:
            pass
        return ""
