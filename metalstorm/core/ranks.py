"""Metalstorm Pilot Ranks & Levels progression data and XP calculation helpers.

Data sourced from https://metalstorm.wiki.gg/wiki/Ranks (all 21 Pilot Ranks,
from Recruit Lv.1-9 through Air Marshal Lv.200+).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional, Tuple


@dataclass(frozen=True)
class PilotRank:
    """Definition of a single Metalstorm Pilot Rank tier."""

    index: int
    name: str
    min_level: int
    max_level: Optional[int]  # None for Air Marshal (Lv.200+)
    xp_start: int  # Cumulative XP required to reach this rank
    xp_to_next: int  # XP required to advance to the next rank (or Lv.200->209 span for Air Marshal)
    total_to_200: int  # Remaining XP from start of this rank to Air Marshal (Lv.200)

    @property
    def level_range_label(self) -> str:
        if self.max_level is None:
            return f"Lv.{self.min_level}+"
        return f"Lv.{self.min_level}–{self.max_level}"


TOTAL_XP_TO_AIR_MARSHAL = 628_250

# Exact 21 Pilot Ranks from metalstorm.wiki.gg/wiki/Ranks
_RAW_RANKS: Tuple[Tuple[str, int, Optional[int], int, int], ...] = (
    ("Recruit", 1, 9, 1_185, 628_250),
    ("Airman Basic", 10, 19, 2_180, 627_065),
    ("Airman", 20, 29, 3_950, 624_885),
    ("Senior Airman", 30, 39, 6_750, 620_935),
    ("Sergeant", 40, 49, 9_810, 614_185),
    ("Master Sergeant", 50, 59, 14_250, 604_375),
    ("Officer Cadet", 60, 69, 19_250, 590_125),
    ("Second Lieutenant", 70, 79, 24_250, 570_875),
    ("Lieutenant", 80, 89, 28_750, 546_625),
    ("Captain", 90, 99, 34_125, 517_875),
    ("Flight Captain", 100, 109, 37_125, 483_750),
    ("Major", 110, 119, 39_625, 446_625),
    ("Lieutenant Colonel", 120, 129, 42_125, 407_000),
    ("Colonel", 130, 139, 44_625, 364_875),
    ("Wing Commander", 140, 149, 47_125, 320_250),
    ("Brigadier General", 150, 159, 49_625, 273_125),
    ("Major General", 160, 169, 52_125, 223_500),
    ("Lieutenant General", 170, 179, 54_625, 171_375),
    ("General", 180, 189, 57_125, 116_750),
    ("5 Star General", 190, 199, 59_625, 59_625),
    ("Air Marshal", 200, None, 63_250, 0),
)


def _build_ranks() -> Tuple[PilotRank, ...]:
    ranks = []
    cumulative = 0
    for idx, (name, min_lvl, max_lvl, xp_next, to_200) in enumerate(_RAW_RANKS):
        ranks.append(
            PilotRank(
                index=idx,
                name=name,
                min_level=min_lvl,
                max_level=max_lvl,
                xp_start=cumulative,
                xp_to_next=xp_next,
                total_to_200=to_200,
            )
        )
        if max_lvl is not None:
            cumulative += xp_next
    return tuple(ranks)


PILOT_RANKS: Tuple[PilotRank, ...] = _build_ranks()

_LEVEL_RE = re.compile(r"\bLevel\s*:\s*(\d+)\b", re.IGNORECASE)


def parse_level_from_status_description(status_description: Optional[str]) -> Optional[int]:
    """Extract numeric level from Starform playerInfo.statusDescription (e.g. 'Level: 42')."""
    if not status_description:
        return None
    match = _LEVEL_RE.search(str(status_description))
    if not match:
        return None
    try:
        return int(match.group(1))
    except ValueError:
        return None


def get_rank_for_xp(xp: int) -> PilotRank:
    """Return the PilotRank corresponding to the given cumulative playerXp."""
    safe_xp = max(0, int(xp))
    current = PILOT_RANKS[0]
    for rank in PILOT_RANKS:
        if safe_xp >= rank.xp_start:
            current = rank
        else:
            break
    return current


def get_rank_for_level(level: int) -> PilotRank:
    """Return the PilotRank corresponding to the given pilot level."""
    safe_lvl = max(1, int(level))
    for rank in PILOT_RANKS:
        if rank.max_level is None or safe_lvl <= rank.max_level:
            return rank
    return PILOT_RANKS[-1]


def _estimate_air_marshal_level(xp_above_200: int) -> int:
    """Estimate pilot level >= 200 using wiki scaling (+50 XP/lvl 200-299, +100 XP/lvl 300+)."""
    rem = max(0, int(xp_above_200))
    level = 200
    step = 6_100  # sum(6100 + 50*k for k in 0..9) == 63,250
    while rem >= step and level < 1000:
        rem -= step
        level += 1
        step += 50 if level < 300 else 100
    return level


@dataclass(frozen=True)
class PilotRankProgress:
    """Computed current pilot rank, level, and XP progress metrics."""

    rank: PilotRank
    next_rank: Optional[PilotRank]
    xp: Optional[int]
    level: Optional[int]
    level_is_estimated: bool
    status_level: Optional[int]
    xp_into_rank: int
    xp_for_next_rank: int
    xp_remaining_to_next: int
    rank_progress_pct: float
    air_marshal_progress_pct: float
    xp_remaining_to_air_marshal: int


def compute_pilot_rank_progress(
    xp: Optional[int],
    status_level: Optional[int] = None,
) -> PilotRankProgress:
    """Compute pilot rank and XP progression from playerData.playerXp and statusDescription level."""
    if xp is not None:
        safe_xp = max(0, int(xp))
        rank = get_rank_for_xp(safe_xp)
        next_rank = PILOT_RANKS[rank.index + 1] if rank.index + 1 < len(PILOT_RANKS) else None
        xp_into_rank = safe_xp - rank.xp_start

        if next_rank is not None:
            xp_for_next = rank.xp_to_next
            xp_rem_next = max(0, xp_for_next - xp_into_rank)
            rank_pct = min(100.0, max(0.0, (xp_into_rank / xp_for_next) * 100.0)) if xp_for_next > 0 else 100.0
        else:
            xp_for_next = rank.xp_to_next
            xp_rem_next = 0
            rank_pct = 100.0

        # Use statusDescription "Level: N" directly when it matches this XP rank's level range;
        # otherwise estimate the pilot level from XP so inconsistent hangar/status levels never skew the rank.
        if (
            status_level is not None
            and status_level >= rank.min_level
            and (rank.max_level is None or status_level <= rank.max_level)
        ):
            level: Optional[int] = int(status_level)
            level_is_estimated = False
        elif rank.max_level is not None:
            span = rank.max_level - rank.min_level + 1
            offset = min(span - 1, int((xp_into_rank / rank.xp_to_next) * span)) if rank.xp_to_next > 0 else 0
            level = rank.min_level + offset
            level_is_estimated = True
        else:
            level = _estimate_air_marshal_level(xp_into_rank)
            level_is_estimated = True

        am_pct = min(100.0, max(0.0, (safe_xp / TOTAL_XP_TO_AIR_MARSHAL) * 100.0))
        am_rem = max(0, TOTAL_XP_TO_AIR_MARSHAL - safe_xp)

        return PilotRankProgress(
            rank=rank,
            next_rank=next_rank,
            xp=safe_xp,
            level=level,
            level_is_estimated=level_is_estimated,
            status_level=status_level,
            xp_into_rank=xp_into_rank,
            xp_for_next_rank=xp_for_next,
            xp_remaining_to_next=xp_rem_next,
            rank_progress_pct=rank_pct,
            air_marshal_progress_pct=am_pct,
            xp_remaining_to_air_marshal=am_rem,
        )

    if status_level is not None:
        safe_lvl = max(1, int(status_level))
        rank = get_rank_for_level(safe_lvl)
        next_rank = PILOT_RANKS[rank.index + 1] if rank.index + 1 < len(PILOT_RANKS) else None
        if rank.max_level is not None:
            span = rank.max_level - rank.min_level + 1
            rank_pct = min(100.0, max(0.0, ((safe_lvl - rank.min_level) / span) * 100.0))
            am_pct = min(100.0, max(0.0, (rank.xp_start / TOTAL_XP_TO_AIR_MARSHAL) * 100.0))
            am_rem = rank.total_to_200
        else:
            rank_pct = 100.0
            am_pct = 100.0
            am_rem = 0
        return PilotRankProgress(
            rank=rank,
            next_rank=next_rank,
            xp=None,
            level=safe_lvl,
            level_is_estimated=False,
            status_level=safe_lvl,
            xp_into_rank=0,
            xp_for_next_rank=rank.xp_to_next,
            xp_remaining_to_next=rank.xp_to_next if next_rank is not None else 0,
            rank_progress_pct=rank_pct,
            air_marshal_progress_pct=am_pct,
            xp_remaining_to_air_marshal=am_rem,
        )

    first = PILOT_RANKS[0]
    return PilotRankProgress(
        rank=first,
        next_rank=PILOT_RANKS[1],
        xp=None,
        level=None,
        level_is_estimated=False,
        status_level=None,
        xp_into_rank=0,
        xp_for_next_rank=first.xp_to_next,
        xp_remaining_to_next=first.xp_to_next,
        rank_progress_pct=0.0,
        air_marshal_progress_pct=0.0,
        xp_remaining_to_air_marshal=TOTAL_XP_TO_AIR_MARSHAL,
    )
