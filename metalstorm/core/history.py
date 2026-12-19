"""Per-account stats history storage and progression analytics.

Stores timestamped snapshots alongside each account's session file:
  - Slot 0 -> history.json
  - Slot 1 -> history_1.json
  - Slot N -> history_N.json
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

from metalstorm.core.models import AccountStats
from metalstorm.core.session import DEFAULT_SESSION_DIR


def history_path_for_slot(slot: int, base_dir: Path = DEFAULT_SESSION_DIR) -> Path:
    """Return history.json for slot 0, or history_<slot>.json for slot >= 1."""
    if slot <= 0:
        return Path(base_dir) / "history.json"
    return Path(base_dir) / f"history_{slot}.json"


@dataclass(frozen=True)
class StatSnapshot:
    timestamp: str
    account_id: str
    callsign: str
    total_trophies: int
    total_peak_trophies: int
    total_matches: int
    total_wins: int
    total_mvps: int
    win_rate_pct: float
    aircraft_count: int
    hangar_level: Optional[int]
    per_plane_trophies: Dict[str, int]

    @property
    def short_time(self) -> str:
        try:
            dt = datetime.fromisoformat(self.timestamp)
            return dt.strftime("%m/%d ") + dt.strftime("%I:%M %p").lstrip("0")
        except ValueError:
            return self.timestamp[:16]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "account_id": self.account_id,
            "callsign": self.callsign,
            "total_trophies": self.total_trophies,
            "total_peak_trophies": self.total_peak_trophies,
            "total_matches": self.total_matches,
            "total_wins": self.total_wins,
            "total_mvps": self.total_mvps,
            "win_rate_pct": round(self.win_rate_pct, 2),
            "aircraft_count": self.aircraft_count,
            "hangar_level": self.hangar_level,
            "per_plane_trophies": self.per_plane_trophies,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StatSnapshot":
        return cls(
            timestamp=str(data.get("timestamp") or ""),
            account_id=str(data.get("account_id") or ""),
            callsign=str(data.get("callsign") or ""),
            total_trophies=int(data.get("total_trophies") or 0),
            total_peak_trophies=int(data.get("total_peak_trophies") or 0),
            total_matches=int(data.get("total_matches") or 0),
            total_wins=int(data.get("total_wins") or 0),
            total_mvps=int(data.get("total_mvps") or 0),
            win_rate_pct=float(data.get("win_rate_pct") or 0.0),
            aircraft_count=int(data.get("aircraft_count") or 0),
            hangar_level=int(data["hangar_level"]) if data.get("hangar_level") is not None else None,
            per_plane_trophies=dict(data.get("per_plane_trophies") or {}),
        )


class HistoryStore:
    """Appends and queries deduplicated stat snapshots for an account slot."""

    MAX_SNAPSHOTS = 10_000

    def __init__(self, history_path: Path) -> None:
        self.history_path = Path(history_path)
        self.snapshots: List[StatSnapshot] = []
        self.load()

    def load(self) -> None:
        self.snapshots = []
        if not self.history_path.exists():
            return
        try:
            raw = json.loads(self.history_path.read_text(encoding="utf-8"))
            items = raw.get("snapshots") if isinstance(raw, dict) else raw
            if isinstance(items, list):
                self.snapshots = [StatSnapshot.from_dict(x) for x in items if isinstance(x, dict)]
        except Exception:
            self.snapshots = []

    def save(self) -> None:
        try:
            self.history_path.parent.mkdir(parents=True, exist_ok=True)
            payload = {"snapshots": [s.to_dict() for s in self.snapshots[-self.MAX_SNAPSHOTS :]]}
            self.history_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except Exception:
            pass

    def record(self, account: AccountStats) -> bool:
        """Record a snapshot if it is the first one or if any key stat changed since the last snapshot."""
        snap = StatSnapshot(
            timestamp=account.fetched_at.isoformat(timespec="seconds"),
            account_id=account.account_id,
            callsign=account.display_callsign,
            total_trophies=account.total_trophies,
            total_peak_trophies=account.total_peak_trophies,
            total_matches=account.total_matches,
            total_wins=account.total_wins,
            total_mvps=account.total_mvps,
            win_rate_pct=account.overall_win_rate_pct,
            aircraft_count=len(account.aircraft),
            hangar_level=account.hangar_level,
            per_plane_trophies={a.family_id: a.trophy_count for a in account.aircraft},
        )

        prev = self.latest_for_account(account.account_id)
        if prev is not None and (
            prev.total_trophies == snap.total_trophies
            and prev.total_matches == snap.total_matches
            and prev.total_wins == snap.total_wins
            and prev.total_mvps == snap.total_mvps
            and prev.aircraft_count == snap.aircraft_count
        ):
            return False

        self.snapshots.append(snap)
        if len(self.snapshots) > self.MAX_SNAPSHOTS:
            self.snapshots = self.snapshots[-self.MAX_SNAPSHOTS :]
        self.save()
        return True

    def for_account(self, account_id: str) -> List[StatSnapshot]:
        return [s for s in self.snapshots if s.account_id == account_id]

    def for_account_in_range(
        self,
        account_id: str,
        days: Optional[int] = None,
        now: Optional[datetime] = None,
    ) -> List[StatSnapshot]:
        """Return snapshots for account_id within the last `days` days (None = all).

        When filtering by days, includes the single snapshot immediately preceding
        the cutoff (if any) so deltas and charts have a clean starting baseline.
        """
        all_snaps = self.for_account(account_id)
        if days is None or not all_snaps:
            return all_snaps

        ref_now = now or datetime.now()
        cutoff = ref_now - timedelta(days=days)
        in_window: List[StatSnapshot] = []
        last_before: Optional[StatSnapshot] = None

        for snap in all_snaps:
            try:
                ts = datetime.fromisoformat(snap.timestamp)
                if ts.tzinfo is not None and cutoff.tzinfo is None:
                    ts = ts.astimezone().replace(tzinfo=None)
            except ValueError:
                in_window.append(snap)
                continue

            if ts >= cutoff:
                in_window.append(snap)
            else:
                last_before = snap

        if in_window and last_before is not None:
            return [last_before] + in_window
        return in_window

    def latest_for_account(self, account_id: str) -> Optional[StatSnapshot]:
        items = self.for_account(account_id)
        return items[-1] if items else None

    def clear_account(self, account_id: Optional[str] = None) -> None:
        if account_id is None:
            self.snapshots = []
        else:
            self.snapshots = [s for s in self.snapshots if s.account_id != account_id]
        self.save()
