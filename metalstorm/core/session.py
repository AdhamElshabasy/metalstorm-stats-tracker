"""Local session persistence for Metalstorm auth tokens."""

from __future__ import annotations

import json
import random
import string
import time
from pathlib import Path
from typing import Optional

# Keep session.json at the project root so existing sessions persist seamlessly
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SESSION_PATH = PROJECT_ROOT / "session.json"


def now_ms() -> int:
    return int(time.time() * 1000)


def generate_browser_id() -> str:
    alphabet = string.ascii_letters + string.digits
    return "browser-id:" + "".join(random.choices(alphabet, k=16))


class SessionStore:
    """Loads, validates, and persists Starform ID tokens on disk."""

    def __init__(self, session_path: Path = DEFAULT_SESSION_PATH) -> None:
        self.session_path = Path(session_path)
        self.email: str = ""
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
            "access_token": self.access_token,
            "access_expires_ms": self.access_expires_ms,
            "refresh_token": self.refresh_token,
            "refresh_expires_ms": self.refresh_expires_ms,
            "selected_account_id": self.selected_account_id,
            "browser_id": self.browser_id,
        }
        try:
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
            mins = max(1, int((self.access_expires_ms - now_ms()) / 60000))
            if mins >= 120:
                return f"Session active ({mins // 60}h left)"
            return f"Session active ({mins}m left)"
        if self.is_refresh_token_valid():
            return "Session active (auto-refresh ready)"
        return "Not logged in"
