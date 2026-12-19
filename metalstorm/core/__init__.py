"""Core domain models, aircraft catalog, session storage, and API client."""

from metalstorm.core.catalog import (
    AIRCRAFT_CATALOG,
    ASSET_BASE_URL,
    AircraftInfo,
    get_aircraft_info,
    get_all_aircraft,
)
from metalstorm.core.client import BASE_URL, MetalstormClient
from metalstorm.core.models import (
    AccountStats,
    AircraftStat,
    AuthRequiredError,
    MetalstormAPIError,
)
from metalstorm.core.session import DEFAULT_SESSION_PATH, SessionStore

__all__ = [
    "AIRCRAFT_CATALOG",
    "ASSET_BASE_URL",
    "AccountStats",
    "AircraftInfo",
    "AircraftStat",
    "AuthRequiredError",
    "BASE_URL",
    "DEFAULT_SESSION_PATH",
    "MetalstormAPIError",
    "MetalstormClient",
    "SessionStore",
    "get_aircraft_info",
    "get_all_aircraft",
]
