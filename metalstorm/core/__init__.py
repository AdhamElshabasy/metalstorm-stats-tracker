"""Core domain models, aircraft catalog, session storage, and API client."""

from metalstorm.core.catalog import (
    AIRCRAFT_CATALOG,
    ASSET_BASE_URL,
    AircraftInfo,
    get_aircraft_info,
    get_all_aircraft,
    level_multiplier,
    scaled_stat,
)
from metalstorm.core.client import BASE_URL, MetalstormClient
from metalstorm.core.history import HistoryStore, StatSnapshot, history_path_for_slot
from metalstorm.core.models import (
    AccountStats,
    AircraftStat,
    AuthRequiredError,
    MetalstormAPIError,
)
from metalstorm.core.ranks import (
    PILOT_RANKS,
    TOTAL_XP_TO_AIR_MARSHAL,
    PilotRank,
    PilotRankProgress,
    compute_pilot_rank_progress,
    get_rank_for_level,
    get_rank_for_xp,
    parse_level_from_status_description,
)
from metalstorm.core.session import (
    DEFAULT_SESSION_DIR,
    DEFAULT_SESSION_PATH,
    ProfileSummary,
    SessionManager,
    SessionStore,
    migrate_legacy_data_files,
    session_path_for_slot,
)
from metalstorm.core.settings import SettingsStore
from metalstorm.core.updater import (
    ReleaseInfo,
    check_for_update,
    cleanup_old_executables,
    download_release_exe,
    get_download_directory,
    is_newer_version,
    parse_version,
)

__all__ = [
    "AIRCRAFT_CATALOG",
    "ASSET_BASE_URL",
    "AccountStats",
    "AircraftInfo",
    "AircraftStat",
    "AuthRequiredError",
    "BASE_URL",
    "DEFAULT_SESSION_DIR",
    "DEFAULT_SESSION_PATH",
    "HistoryStore",
    "MetalstormAPIError",
    "MetalstormClient",
    "PILOT_RANKS",
    "PilotRank",
    "PilotRankProgress",
    "ProfileSummary",
    "ReleaseInfo",
    "SessionManager",
    "SessionStore",
    "SettingsStore",
    "StatSnapshot",
    "TOTAL_XP_TO_AIR_MARSHAL",
    "compute_pilot_rank_progress",
    "get_rank_for_level",
    "get_rank_for_xp",
    "migrate_legacy_data_files",
    "parse_level_from_status_description",
    "session_path_for_slot",
    "check_for_update",
    "cleanup_old_executables",
    "download_release_exe",
    "get_aircraft_info",
    "get_all_aircraft",
    "get_download_directory",
    "history_path_for_slot",
    "is_newer_version",
    "level_multiplier",
    "parse_version",
    "scaled_stat",
]
