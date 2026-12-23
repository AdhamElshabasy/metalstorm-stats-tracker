"""Domain data models and custom exceptions for Metalstorm stats."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from metalstorm.core.catalog import AircraftInfo
from metalstorm.core.ranks import compute_pilot_rank_progress


class MetalstormAPIError(Exception):
    """Base error for Metalstorm API calls."""


class AuthRequiredError(MetalstormAPIError):
    """Raised when there is no valid session and OTP login is required."""


def humanize_segment(segment: str) -> str:
    """Turn a single camelCase / snake_case / colon-prefixed token into a readable label."""
    cleaned = segment.split(":")[-1]
    spaced = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", cleaned)
    spaced = spaced.replace("_", " ").replace("-", " ")
    upper_words = {"pvp", "pve", "mvp", "mvps", "xp", "id", "url", "kd", "tdm", "as", "ffa"}
    return " ".join(
        w.upper() if w.lower() in upper_words else w.capitalize()
        for w in spaced.split()
    )


def humanize_key(key: str) -> str:
    """Turn a dotted camelCase API field name into a clean readable label."""
    return humanize_segment(key.split(".")[-1])


@dataclass
class AircraftStat:
    family_id: str
    info: AircraftInfo
    plane_level: int = 0
    trophy_count: int = 0
    highest_trophy_count: int = 0
    matches_played: int = 0
    matches_won: int = 0
    mvps: int = 0
    recent_games_won: List[bool] = field(default_factory=list)
    unix_time_last_flown: Optional[int] = None
    equipped_active_ability: Optional[str] = None
    equipped_passive_ability: Optional[str] = None
    equipped_mods: List[Tuple[str, int]] = field(default_factory=list)
    extra_vehicle_counters: Dict[str, Any] = field(default_factory=dict)

    @property
    def win_rate_pct(self) -> float:
        if self.matches_played <= 0:
            return 0.0
        return (self.matches_won / self.matches_played) * 100.0

    @property
    def recent_win_rate_pct(self) -> Optional[float]:
        if not self.recent_games_won:
            return None
        wins = sum(1 for w in self.recent_games_won if w is True)
        return (wins / len(self.recent_games_won)) * 100.0

    @property
    def mods_summary(self) -> str:
        parts = []
        for name, level in self.equipped_mods:
            if name:
                pretty = name.replace("_", " ").replace("-", " ").title()
                parts.append(f"{pretty} (Lv.{level})" if level else pretty)
        return ", ".join(parts) if parts else "None"

    @property
    def last_flown_str(self) -> str:
        if not self.unix_time_last_flown:
            return "Never"
        try:
            ts = self.unix_time_last_flown
            if ts > 1e12:
                ts = ts / 1000.0
            dt = datetime.fromtimestamp(ts, tz=timezone.utc).astimezone()
            return dt.strftime("%Y-%m-%d ") + dt.strftime("%I:%M %p").lstrip("0")
        except (ValueError, OSError, OverflowError):
            return str(self.unix_time_last_flown)


@dataclass
class AccountStats:
    account_id: str
    player_name: str
    guild_name: str
    guild_tag: str
    player_icon_url: str
    creation_time: str
    last_session_time: str
    aircraft: List[AircraftStat]
    career_summary: Dict[str, Any]
    raw_account_data: Dict[str, Any]
    fetched_at: datetime
    hangar_level: Optional[int] = None
    hangar_points: Optional[int] = None
    xp: Optional[int] = None
    pilot_level: Optional[int] = None
    equipped_family_id: Optional[str] = None

    @property
    def total_trophies(self) -> int:
        return sum(a.trophy_count for a in self.aircraft)

    @property
    def total_peak_trophies(self) -> int:
        return sum(a.highest_trophy_count for a in self.aircraft)

    @property
    def total_matches(self) -> int:
        return sum(a.matches_played for a in self.aircraft)

    @property
    def total_wins(self) -> int:
        return sum(a.matches_won for a in self.aircraft)

    @property
    def total_mvps(self) -> int:
        return sum(a.mvps for a in self.aircraft)

    @property
    def overall_win_rate_pct(self) -> float:
        if self.total_matches <= 0:
            return 0.0
        return (self.total_wins / self.total_matches) * 100.0

    @property
    def display_callsign(self) -> str:
        name = self.player_name or f"Pilot {self.account_id[:8]}"
        if self.guild_tag:
            return f"[{self.guild_tag}] {name}"
        return name

    @property
    def owned_by_family(self) -> Dict[str, AircraftStat]:
        return {a.family_id: a for a in self.aircraft}

    def grouped_career_cards(self) -> Dict[str, List[Tuple[str, str]]]:
        """Group all career/profile/account stats into clean human-readable sections."""
        groups: Dict[str, List[Tuple[str, str]]] = {
            "Combat & Performance": [
                ("Total Trophies", f"{self.total_trophies:,}"),
                ("Peak Trophies", f"{self.total_peak_trophies:,}"),
                ("Matches Played", f"{self.total_matches:,}"),
                ("Matches Won", f"{self.total_wins:,}"),
                ("Overall Win Rate", f"{self.overall_win_rate_pct:.1f}%"),
                ("Aircraft Unlocked", f"{len(self.aircraft)}"),
            ],
            "Hangar & Progression": [],
            "Pilot & Account": [
                ("Callsign", self.display_callsign),
                ("Squadron", self.guild_name or "Independent"),
                ("Enlisted", self.creation_time),
                ("Last Game Session", self.last_session_time),
            ],
            "Additional Career Counters": [],
        }

        if self.total_mvps > 0:
            groups["Combat & Performance"].append(("Total MVPs", f"{self.total_mvps:,}"))
        if self.hangar_level is not None:
            groups["Hangar & Progression"].append(("Hangar Level", str(self.hangar_level)))
        if self.hangar_points is not None:
            groups["Hangar & Progression"].append(("Hangar Points", f"{self.hangar_points:,}"))
        if self.xp is not None or self.pilot_level is not None:
            rank_prog = compute_pilot_rank_progress(self.xp, self.pilot_level)
            groups["Hangar & Progression"].append(("Pilot Rank", rank_prog.rank.name))
            if rank_prog.level is not None:
                lvl_str = f"Lv.{rank_prog.level}" if not rank_prog.level_is_estimated else f"~Lv.{rank_prog.level}"
                groups["Hangar & Progression"].append(("Pilot Level", lvl_str))
        if self.xp is not None:
            groups["Hangar & Progression"].append(("Pilot XP", f"{self.xp:,}"))

        skip_leaves = {
            "playername", "guildname", "guildtag", "playericonurl", "playerbannerurl",
            "creationtime", "lastsessionstarttimeunix", "hangarlevel", "hangarpoints",
            "xp", "playerxp",
        }
        container_wrappers = {
            "countersbygamemode", "bygamemode", "gamemodes", "gamemodecounters",
            "countersbymode", "countersbyplaylist", "countersbymap", "countersbytype",
            "countersbycategory", "modes", "playlists",
        }
        mode_groups: Dict[str, List[Tuple[str, str]]] = {}

        for raw_key, raw_val in sorted(self.career_summary.items()):
            parts = raw_key.split(".")
            leaf = parts[-1].lower()
            if leaf in skip_leaves or "url" in leaf or raw_val is None or raw_val == "":
                continue
            label = humanize_segment(parts[-1])
            if isinstance(raw_val, bool):
                val_str = "Yes" if raw_val else "No"
            elif isinstance(raw_val, int):
                val_str = f"{raw_val:,}"
            elif isinstance(raw_val, float):
                val_str = f"{raw_val:,.2f}"
            else:
                val_str = str(raw_val)

            # Detect nested sub-groups (e.g. Career.countersByGameModeCategory.priorityTarget.pvpScore)
            if len(parts) >= 3 and parts[0] in ("Career", "PlayerData"):
                middle = [
                    p
                    for p in parts[1:-1]
                    if p.lower() not in container_wrappers
                    and not p.lower().startswith("countersby")
                    and not p.lower().startswith("by")
                ]
                if middle:
                    # Use only the specific mode/category segment for a concise, clean card header
                    section_name = humanize_segment(middle[-1])
                    mode_groups.setdefault(section_name, []).append((label, val_str))
                    continue

            if raw_key.startswith("Total.") or raw_key.startswith("Career."):
                if any(w in leaf for w in ("hangar", "level", "xp", "rank", "point", "unlock", "tier", "pass")):
                    groups["Hangar & Progression"].append((label, val_str))
                else:
                    prefix = "Fleet Total " if raw_key.startswith("Total.") else ""
                    groups["Additional Career Counters"].append((f"{prefix}{label}", val_str))
            elif raw_key.startswith("PlayerData."):
                if any(w in leaf for w in ("hangar", "level", "xp", "rank", "point", "currency", "gold", "silver", "credit")):
                    groups["Hangar & Progression"].append((label, val_str))
                else:
                    groups["Additional Career Counters"].append((label, val_str))
            elif raw_key.startswith("Account.") or raw_key.startswith("Profile."):
                groups["Pilot & Account"].append((label, val_str))
            else:
                groups["Additional Career Counters"].append((label, val_str))

        # Place specific game modes first, followed by any "Overall" summary card
        ordered: Dict[str, List[Tuple[str, str]]] = {}
        if groups["Combat & Performance"]:
            ordered["Combat & Performance"] = groups["Combat & Performance"]
        sorted_modes = sorted(
            mode_groups.keys(),
            key=lambda title: (1 if "overall" in title.lower() else 0, title.lower()),
        )
        for mode_title in sorted_modes:
            ordered[mode_title] = mode_groups[mode_title]
        for key in ("Hangar & Progression", "Pilot & Account", "Additional Career Counters"):
            if groups[key]:
                ordered[key] = groups[key]
        return ordered
