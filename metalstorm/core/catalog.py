"""Aircraft metadata, full flight/weapon specs, and local high-res image paths."""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

ASSET_BASE_URL = "https://starform-playmetalstorm-assets.s3.us-west-2.amazonaws.com/"


def _resolve_assets_dir() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / "metalstorm" / "assets"  # type: ignore[attr-defined]
    return Path(__file__).resolve().parents[1] / "assets"


ASSETS_DIR = _resolve_assets_dir()
PLANES_IMG_DIR = ASSETS_DIR / "planes"
SPECS_JSON_PATH = ASSETS_DIR / "aircraft_specs.json"


@dataclass(frozen=True)
class AircraftInfo:
    family_id: str
    name: str
    designation: str
    role: str
    icon: str
    ability: str
    vehicle_config_id: Optional[str] = None
    hangar_level: int = 1
    difficulty: int = 1
    ratings: Dict[str, int] = field(default_factory=dict)
    traits: List[str] = field(default_factory=list)
    stats: Dict[str, Any] = field(default_factory=dict)
    weapons: Dict[str, Any] = field(default_factory=dict)
    image_path: Optional[Path] = None
    upcoming: bool = False
    release_note: str = ""
    abilities: Dict[str, str] = field(default_factory=dict)

    @property
    def full_name(self) -> str:
        if self.designation and self.designation.lower() not in self.name.lower():
            return f"{self.name} {self.designation}".strip()
        return self.name.strip()

    @property
    def icon_url(self) -> str:
        return f"{ASSET_BASE_URL}plane-icons/{self.icon}" if self.icon else ""

    @property
    def health(self) -> int:
        return int(self.stats.get("health") or 0)

    @property
    def top_speed_ab(self) -> int:
        return int(self.stats.get("topSpeedAfterburner") or self.stats.get("topSpeed") or 0)

    @property
    def radar_range(self) -> float:
        return float(self.stats.get("radarRange") or 0.0)

    @property
    def turn_rate(self) -> float:
        return float(self.stats.get("turnRate") or 0.0)


FAMILY_TO_VEHICLE_CONFIG: Dict[str, str] = {
    "family:f5e": "aircraft:f5-v2",
    "family:miiie": "aircraft:mirage-iii",
    "family:mirage-f1": "aircraft:mirage-f1",
    "family:mig21bis": "aircraft:mig21-v2",
    "family:mig19p": "aircraft:mig19",
    "family:mig23mld": "aircraft:mig23-v3",
    "family:jf17": "aircraft:jf17",
    "family:f16c": "aircraft:f16-v2",
    "family:jas39e-gripen": "aircraft:jas39",
    "family:f100d": "aircraft:f100",
    "family:j35f": "aircraft:draken",
    "family:f106a": "aircraft:f106",
    "family:ja37di-viggen": "aircraft:ja37",
    "family:j10": "aircraft:j10",
    "family:mig29a": "aircraft:mig29",
    "family:f18c": "aircraft:f18-v2",
    "family:rafale": "aircraft:rafale",
    "family:typhoon": "aircraft:typhoon-v2",
    "family:f35c": "aircraft:f35c",
    "family:f4e": "aircraft:f4-v2",
    "family:su27sm3": "aircraft:su27-v2",
    "family:f15c": "aircraft:f15c-v2",
    "family:su33": "aircraft:su33",
    "family:su30": "aircraft:su30",
    "family:f18f": "aircraft:f18f",
    "family:su35s": "aircraft:su35s",
    "family:su57": "aircraft:su57",
    "family:f22a": "aircraft:f22",
    "family:f111f": "aircraft:f111",
    "family:f14a": "aircraft:f14d",
    "family:mig31bm": "aircraft:mig31-v2",
    "family:j20": "aircraft:j20",
    "family:a6e": "aircraft:a6",
    "family:a4m": "aircraft:a4",
    "family:jaguar": "aircraft:jaguar",
    "family:su17m4": "aircraft:su22",
    "family:su25t": "aircraft:su25",
    "family:a10a": "aircraft:a10",
    "family:su34": "aircraft:su34",
    "family:mirage-2000": "aircraft:mirage-2000",
    "family:tornado": "aircraft:tornado",
    "family:su47": "aircraft:su47",
    "family:kf21": "aircraft:kf21",
    "family:f20": "aircraft:f20",
    "family:lightning": "aircraft:lightning",
    "family:yf23": "aircraft:f23",
}


_RAW_AIRCRAFT = {
    "family:su35s": ("Su-35", "Super Flanker", "Heavy Fighter", "jet-su35s-icon-solid.png", "special-isolated-generic-cannons-small"),
    "family:a6e": ("A-6", "Intruder", "Attack", "jet-a6e-icon-solid.png", "special-isolated-a6-small"),
    "family:f5e": ("F-5", "Tiger", "Light Fighter", "jet-f5-icon-solid.png", "special-isolated-f5-small"),
    "family:j35f": ("J35", "Draken", "Medium Fighter", "jet-saab35-draken-icon-solid.png", "special-isolated-j35-small"),
    "family:miiie": ("M.III", "Mirage", "Light Fighter", "jet-mirage-iii-icon-solid.png", "special-isolated-miii-small"),
    "family:mig19p": ("MiG-19", "Farmer", "Light Fighter", "jet-mig19-icon-solid.png", "special-isolated-generic-cannons-small"),
    "family:mig21bis": ("MiG-21", "Fishbed", "Light Fighter", "jet-mig21-icon-solid.png", "special-isolated-mig21-small"),
    "family:a4m": ("A-4", "Skyhawk", "Attack", "jet-a4-icon-solid.png", "special-isolated-generic-cannons-small"),
    "family:a10a": ("A-10", "Thunderbolt", "Attack", "jet-a10-icon-solid.png", "special-isolated-generic-health-small"),
    "family:f100d": ("F-100", "Super Sabre", "Medium Fighter", "jet-f100-icon-solid.png", "special-isolated-generic-cannons-small"),
    "family:f106a": ("F-106", "Delta Dart", "Medium Fighter", "jet-f106a-icon-solid.png", "special-isolated-f106-small"),
    "family:f111f": ("F-111", "Aardvark", "Interceptor", "jet-f111-icon-solid.png", "special-isolated-generic-fuel-small"),
    "family:f14a": ("F-14", "Tomcat", "Interceptor", "jet-f14d-icon-solid.png", "special-isolated-f14-small"),
    "family:f15c": ("F-15", "Eagle", "Heavy Fighter", "jet-f15c-icon-solid.png", "special-isolated-generic-flares-small"),
    "family:f16c": ("F-16", "Fighting Falcon", "Light Fighter", "jet-f16-icon-solid.png", "special-isolated-generic-flares-small"),
    "family:f4e": ("F-4", "Phantom", "Heavy Fighter", "jet-f4-icon-solid.png", "special-isolated-f4-small"),
    "family:f18c": ("F/A-18", "Hornet", "Medium Fighter", "jet-f18c-icon-solid.png", "special-isolated-generic-fuel-small"),
    "family:ja37di-viggen": ("JA37", "Viggen", "Medium Fighter", "jet-ja37di-viggen-icon-solid.png", "special-isolated-generic-fuel-small"),
    "family:mig23mld": ("MiG-23", "Flogger", "Light Fighter", "jet-mig23-icon-solid.png", "special-isolated-mig23-small"),
    "family:mig29a": ("MiG-29", "Fulcrum", "Medium Fighter", "jet-mig29-icon-solid.png", "special-isolated-generic-fuel-small"),
    "family:mig31bm": ("MiG-31", "Foxhound", "Interceptor", "jet-mig31-icon-solid.png", "special-isolated-generic-fuel-small"),
    "family:su27sm3": ("Su-27", "Flanker", "Heavy Fighter", "jet-su27-icon-solid.png", "special-isolated-generic-health-small"),
    "family:su33": ("Su-33", "Sea Flanker", "Heavy Fighter", "jet-su33-icon-solid.png", "special-isolated-generic-fuel-small"),
    "family:su34": ("Su-34", "Fullback", "Attack", "jet-su34-icon-solid.png", "special-isolated-generic-health-small"),
    "family:f18f": ("F/A-18F", "Super Hornet", "Heavy Fighter", "jet-f18f-icon-solid.png", "special-isolated-generic-cannons-small"),
    "family:mirage-f1": ("F1", "Mirage", "Light Fighter", "jet-mirage-f1c-icon-solid.png", "special-isolated-escapeArtist-small"),
    "family:jaguar": ("GR3", "Jaguar", "Attack", "jet-jaguar-icon-solid.png", "special-isolated-GR3-small"),
    "family:su17m4": ("Su-22", "Fitter", "Attack", "jet-su22-icon-solid.png", "special-isolated-su22-small"),
    "family:su25t": ("Su-25", "Frogfoot", "Attack", "jet-su25-icon-solid.png", "special-isolated-fireEverything-small"),
    "family:su30": ("Su-30", "Strike Flanker", "Heavy Fighter", "jet-su30-icon-solid.png", "special-isolated-generic-flares-small"),
    "family:f22a": ("F-22", "Raptor", "Heavy Fighter", "jet-f22-icon-solid.png", "special-isolated-generic-flares-small"),
    "family:f35c": ("F-35", "Lightning", "Medium Fighter", "jet-f35c-icon-solid.png", "special-isolated-generic-fuel-small"),
    "family:typhoon": ("FGR4", "Typhoon", "Medium Fighter", "jet-typhoon-icon-solid.png", "special-isolated-generic-fuel-small"),
    "family:j20": ("J-20", "Mighty Dragon", "Interceptor", "jet-j20-icon-solid.png", "special-isolated-generic-flares-small"),
    "family:su57": ("Su-57", "Felon", "Heavy Fighter", "jet-su57-icon-solid.png", "special-isolated-generic-cannons-small"),
    "family:j10": ("J-10", "Firebird", "Medium Fighter", "jet-j10-icon-solid.png", "special-isolated-j10-small"),
    "family:mirage-2000": ("Mirage", "2000", "Medium Fighter", "jet-mirage-2000-icon-solid.png", "special-isolated-mirage2000-small"),
    "family:tornado": ("Tornado", "ADV", "Heavy Fighter", "jet-tornado-icon-solid.png", "special-isolated-towed-decoy-small"),
    "family:su47": ("Su-47", "Berkut", "Heavy Fighter", "jet-su47-icon-solid.png", "special-isolated-kulbit-small"),
    "family:jf17": ("JF-17", "Thunder", "Light Fighter", "jet-jf17-icon-solid.png", "special-isolated-terrain-boost-small"),
    "family:rafale": ("F3-R", "Rafale", "Medium Fighter", "jet-rafale-b-icon-solid.png", "special-isolated-arcPulse-small"),
    "family:jas39e-gripen": ("JAS39", "Gripen", "Light Fighter", "jet-jas39e-gripen-icon-solid.png", "special-isolated-deception-small"),
    "family:kf21": ("KF-21", "Boramae", "Medium Fighter", "jet-kf21-icon-solid.png", "special-isolated-drawFire-small"),
    "family:f20": ("F-20", "Tigershark", "Light Fighter", "jet-f20-icon-solid.png", "special-isolated-f20-small"),
    "family:lightning": ("Lightning", "F.53", "Interceptor", "jet-lightning-icon-solid.png", "special-isolated-lightning-small"),
    "family:yf23": ("YF-23", "Black Widow", "Interceptor", "jet-f23-icon-solid.png", "special-isolated-missileRedirect-small"),
}


def _load_specs_json() -> Dict[str, Dict[str, Any]]:
    if not SPECS_JSON_PATH.exists():
        return {}
    try:
        return json.loads(SPECS_JSON_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _build_catalog() -> Dict[str, AircraftInfo]:
    specs_map = _load_specs_json()
    catalog: Dict[str, AircraftInfo] = {}

    all_families = list(_RAW_AIRCRAFT.keys())
    for fid in specs_map.keys():
        if fid not in _RAW_AIRCRAFT:
            all_families.append(fid)

    for family_id in all_families:
        spec = specs_map.get(family_id) or {}
        if family_id in _RAW_AIRCRAFT:
            name, designation, role, icon, ability = _RAW_AIRCRAFT[family_id]
        else:
            name = str(spec.get("name") or family_id.replace("family:", "").upper())
            designation = ""
            role = str(spec.get("role") or "Unknown")
            icon = ""
            ability = ""

        # Prefer clean full display name from specs if available
        if spec.get("name"):
            name = str(spec["name"])
            designation = ""

        img_file = spec.get("image_file")
        img_path = (PLANES_IMG_DIR / img_file) if img_file else None
        if img_path is not None and not img_path.exists():
            img_path = None

        catalog[family_id] = AircraftInfo(
            family_id=family_id,
            name=name,
            designation=designation,
            role=str(spec.get("role") or role),
            icon=icon,
            ability=ability,
            vehicle_config_id=spec.get("vehicle_config_id") or FAMILY_TO_VEHICLE_CONFIG.get(family_id),
            hangar_level=int(spec.get("hangar_level") or 1),
            difficulty=int(spec.get("difficulty") or 1),
            ratings=dict(spec.get("ratings") or {}),
            traits=list(spec.get("traits") or []),
            stats=dict(spec.get("stats") or {}),
            weapons=dict(spec.get("weapons") or {}),
            image_path=img_path,
            upcoming=bool(spec.get("upcoming", False)),
            release_note=str(spec.get("release_note") or ""),
            abilities=dict(spec.get("abilities") or {}),
        )

    return catalog


AIRCRAFT_CATALOG: Dict[str, AircraftInfo] = _build_catalog()


def get_aircraft_info(family_id: str) -> AircraftInfo:
    """Return known AircraftInfo or a readable fallback for newly released planes."""
    if family_id in AIRCRAFT_CATALOG:
        return AIRCRAFT_CATALOG[family_id]
    pretty = family_id.replace("family:", "").replace("-", " ").upper()
    return AircraftInfo(
        family_id=family_id,
        name=pretty,
        designation="",
        role="Unknown",
        icon="",
        ability="",
        vehicle_config_id=FAMILY_TO_VEHICLE_CONFIG.get(family_id),
    )


def get_all_aircraft() -> List[AircraftInfo]:
    """Return the full aircraft catalog sorted by Hangar Level then name."""
    return sorted(AIRCRAFT_CATALOG.values(), key=lambda a: (a.hangar_level, a.full_name.lower()))


def level_multiplier(level: int) -> float:
    """Metalstorm linear upgrade multiplier from Level 1 (1.0x) to Level 20 (2.0x)."""
    clamped = max(1, min(20, int(level)))
    return 1.0 + (clamped - 1) / 19.0


def scaled_stat(base_value: float, level: int) -> int:
    """Scale a Level-1 base stat (HP or weapon damage) to the given upgrade level (1..20)."""
    return int(round(float(base_value) * level_multiplier(level)))
