"""Local multi-account session persistence for Metalstorm auth tokens.

Slot 0 is always `session.json` (preserving backwards compatibility with existing installs).
Additional alt accounts are stored as `session_1.json`, `session_2.json`, etc.
"""

from __future__ import annotations

import json
import os
import random
import re
import shutil
import string
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

PROJECT_ROOT = Path(__file__).resolve().parents[2]
_SESSION_SLOT_RE = re.compile(r"^session_(\d+)\.json$", re.IGNORECASE)
_LEGACY_DATA_RE = re.compile(
    r"^(?:session(?:_\d+)?|history(?:_\d+)?|active_session)\.json$",
    re.IGNORECASE,
)


def migrate_legacy_data_files(root_dir: Path, data_dir: Path) -> List[str]:
    """Silently move legacy root-level session/history JSON files into data_dir.

    Never overwrites a file that already exists inside data_dir.
    Returns the list of migrated filenames.
    """
    moved: List[str] = []
    if not root_dir.exists() or root_dir.resolve() == data_dir.resolve():
        return moved

    legacy_files = [
        item
        for item in root_dir.iterdir()
        if item.is_file() and _LEGACY_DATA_RE.match(item.name)
    ]
    if not legacy_files:
        return moved

    try:
        data_dir.mkdir(parents=True, exist_ok=True)
    except OSError:
        return moved

    for src in legacy_files:
        dst = data_dir / src.name
        if dst.exists():
            continue
        try:
            shutil.move(str(src), str(dst))
            moved.append(src.name)
        except OSError:
            pass
    return moved


def _resolve_session_dir() -> Path:
    """Return the writable `data/` directory where session & history JSON files live."""
    if getattr(sys, "frozen", False):
        exe_dir = Path(sys.executable).resolve().parent
        data_dir = exe_dir / "data"
        try:
            data_dir.mkdir(parents=True, exist_ok=True)
            test_file = data_dir / ".ms_write_test"
            test_file.write_text("", encoding="utf-8")
            test_file.unlink(missing_ok=True)
            migrate_legacy_data_files(exe_dir, data_dir)
            return data_dir
        except OSError:
            local_root = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "MetalstormLiveTracker"
            local_data = local_root / "data"
            local_data.mkdir(parents=True, exist_ok=True)
            migrate_legacy_data_files(local_root, local_data)
            return local_data

    data_dir = PROJECT_ROOT / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    migrate_legacy_data_files(PROJECT_ROOT, data_dir)
    return data_dir


DEFAULT_SESSION_DIR = _resolve_session_dir()
DEFAULT_SESSION_PATH = DEFAULT_SESSION_DIR / "session.json"


def now_ms() -> int:
    return int(time.time() * 1000)


def generate_browser_id() -> str:
    alphabet = string.ascii_letters + string.digits
    return "browser-id:" + "".join(random.choices(alphabet, k=16))


def session_path_for_slot(slot: int, base_dir: Path = DEFAULT_SESSION_DIR) -> Path:
    """Return session.json for slot 0, or session_<slot>.json for slot >= 1."""
    if slot <= 0:
        return Path(base_dir) / "session.json"
    return Path(base_dir) / f"session_{slot}.json"


@dataclass(frozen=True)
class ProfileSummary:
    slot: int
    path: Path
    email: str
    callsign: str
    has_active_session: bool

    @property
    def display_label(self) -> str:
        tag = f"#{self.slot}" if self.slot > 0 else "Main"
        if self.callsign:
            return f"{self.callsign} ({tag})"
        if self.email:
            return f"{self.email} ({tag})"
        return f"Account {self.slot} (Not signed in)"


class SessionStore:
    """Loads, validates, and persists Starform ID tokens for a single account slot."""

    def __init__(self, session_path: Path = DEFAULT_SESSION_PATH) -> None:
        self.session_path = Path(session_path)
        self.email: str = ""
        self.callsign: str = ""
        self.access_token: Optional[str] = None
        self.access_expires_ms: int = 0
        self.refresh_token: Optional[str] = None
        self.refresh_expires_ms: int = 0
        self.selected_account_id: Optional[str] = None
        self.browser_id: str = generate_browser_id()
        self.load()

    def load(self) -> None:
        if not self.session_path.exists():
            return
        try:
            data = json.loads(self.session_path.read_text(encoding="utf-8"))
            self.email = data.get("email", "") or ""
            self.callsign = data.get("callsign", "") or ""
            self.access_token = data.get("access_token")
            self.access_expires_ms = int(data.get("access_expires_ms") or 0)
            self.refresh_token = data.get("refresh_token")
            self.refresh_expires_ms = int(data.get("refresh_expires_ms") or 0)
            self.selected_account_id = data.get("selected_account_id")
            self.browser_id = data.get("browser_id") or generate_browser_id()
        except Exception:
            pass

    def save(self) -> None:
        payload = {
            "email": self.email,
            "callsign": self.callsign,
            "access_token": self.access_token,
            "access_expires_ms": self.access_expires_ms,
            "refresh_token": self.refresh_token,
            "refresh_expires_ms": self.refresh_expires_ms,
            "selected_account_id": self.selected_account_id,
            "browser_id": self.browser_id,
        }
        try:
            self.session_path.parent.mkdir(parents=True, exist_ok=True)
            self.session_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except Exception:
            pass

    def clear_tokens(self, keep_email: bool = True) -> None:
        self.access_token = None
        self.access_expires_ms = 0
        self.refresh_token = None
        self.refresh_expires_ms = 0
        if not keep_email:
            self.email = ""
            self.callsign = ""
            self.selected_account_id = None
        self.save()

    def is_access_token_valid(self, buffer_seconds: int = 60) -> bool:
        return bool(
            self.access_token
            and self.access_expires_ms > (now_ms() + buffer_seconds * 1000)
        )

    def is_refresh_token_valid(self, buffer_seconds: int = 30) -> bool:
        return bool(
            self.refresh_token
            and self.refresh_expires_ms > (now_ms() + buffer_seconds * 1000)
        )

    def has_active_session(self) -> bool:
        return self.is_access_token_valid() or self.is_refresh_token_valid()

    def status_text(self) -> str:
        if self.is_access_token_valid(buffer_seconds=0):
            rem_sec = max(0, int((self.access_expires_ms - now_ms()) // 1000))
            hrs, rem = divmod(rem_sec, 3600)
            mins, secs = divmod(rem, 60)
            return f"Session active ({hrs:02d}:{mins:02d}:{secs:02d})"
        if self.is_refresh_token_valid():
            return "Session active (auto-refresh ready)"
        return "Not logged in"

    def status_tooltip(self) -> str:
        if self.is_access_token_valid(buffer_seconds=0):
            if self.is_refresh_token_valid():
                ref_sec = max(0, int((self.refresh_expires_ms - now_ms()) // 1000))
                days, rem = divmod(ref_sec, 86400)
                hrs = rem // 3600
                return (
                    "Access token countdown. When it reaches 00:00:00, your session "
                    "auto-renews silently on the next refresh — no OTP needed.\n"
                    f"Full refresh session valid for: {days}d {hrs}h."
                )
            return "Access token countdown. When it expires, OTP login will be requested."
        if self.is_refresh_token_valid():
            ref_sec = max(0, int((self.refresh_expires_ms - now_ms()) // 1000))
            days, rem = divmod(ref_sec, 86400)
            hrs = rem // 3600
            return (
                "Access token expired, but your refresh token is still valid.\n"
                f"Click Refresh Stats to renew silently (no OTP needed). Valid for {days}d {hrs}h."
            )
        return "Not logged in. Click Refresh Stats to sign in with Email + OTP."


class SessionManager:
    """Manages multiple account session files (session.json = slot 0, session_1.json = slot 1, ...)."""

    def __init__(self, base_dir: Path = DEFAULT_SESSION_DIR) -> None:
        self.base_dir = Path(base_dir)
        self._state_path = self.base_dir / "active_session.json"

    def list_slots(self) -> List[int]:
        """Return all discovered slot indices, always including slot 0 if no sessions exist."""
        slots = set()
        if self.base_dir.exists():
            if (self.base_dir / "session.json").exists():
                slots.add(0)
            for item in self.base_dir.iterdir():
                if not item.is_file():
                    continue
                m = _SESSION_SLOT_RE.match(item.name)
                if m:
                    slots.add(int(m.group(1)))
        if not slots:
            slots.add(0)
        return sorted(slots)

    def list_profiles(self) -> List[ProfileSummary]:
        """Return ProfileSummary objects for all discovered account slots."""
        profiles: List[ProfileSummary] = []
        for slot in self.list_slots():
            path = session_path_for_slot(slot, self.base_dir)
            store = SessionStore(path)
            profiles.append(
                ProfileSummary(
                    slot=slot,
                    path=path,
                    email=store.email,
                    callsign=store.callsign,
                    has_active_session=store.has_active_session(),
                )
            )
        return profiles

    def get_active_slot(self) -> int:
        """Return the last active slot index (defaults to 0 / session.json)."""
        slots = self.list_slots()
        if self._state_path.exists():
            try:
                data = json.loads(self._state_path.read_text(encoding="utf-8"))
                saved = int(data.get("active_slot", 0))
                if saved in slots:
                    return saved
            except Exception:
                pass
        return slots[0]

    def set_active_slot(self, slot: int) -> None:
        try:
            self.base_dir.mkdir(parents=True, exist_ok=True)
            self._state_path.write_text(json.dumps({"active_slot": int(slot)}, indent=2), encoding="utf-8")
        except Exception:
            pass

    def path_for_slot(self, slot: int) -> Path:
        return session_path_for_slot(slot, self.base_dir)

    def next_available_slot(self) -> int:
        """Return the lowest unused slot index (0 if session.json is empty/absent, else 1, 2, ...)."""
        slot0_path = self.path_for_slot(0)
        if not slot0_path.exists():
            return 0
        slot0 = SessionStore(slot0_path)
        if not slot0.email and not slot0.has_active_session():
            return 0

        existing = set(self.list_slots())
        idx = 1
        while idx in existing:
            idx += 1
        return idx

    def delete_slot(self, slot: int) -> int:
        """Delete an alt session file (or clear slot 0 if it is the only slot). Returns next active slot."""
        path = self.path_for_slot(slot)
        if path.exists():
            try:
                path.unlink()
            except OSError:
                SessionStore(path).clear_tokens(keep_email=False)
        remaining = self.list_slots()
        next_slot = remaining[0]
        self.set_active_slot(next_slot)
        return next_slot
