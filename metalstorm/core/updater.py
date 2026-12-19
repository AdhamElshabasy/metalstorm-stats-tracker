"""GitHub Releases update checker and streaming .exe downloader."""

from __future__ import annotations

import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, List, Optional, Tuple

import requests

from metalstorm import __version__

GITHUB_OWNER = "AdhamElshabasy"
GITHUB_REPO = "metalstorm-stats-tracker"
LATEST_RELEASE_API = f"https://api.github.com/repos/{GITHUB_OWNER}/{GITHUB_REPO}/releases/latest"


@dataclass(frozen=True)
class ReleaseInfo:
    version: str
    tag_name: str
    title: str
    notes: str
    html_url: str
    asset_name: Optional[str] = None
    asset_download_url: Optional[str] = None
    asset_size_bytes: int = 0


def parse_version(version_str: str) -> Tuple[int, ...]:
    """Parse a version tag like 'v1.2.0' or '1.2.0' into a comparable int tuple."""
    cleaned = version_str.strip().lstrip("vV")
    nums = re.findall(r"\d+", cleaned)
    if not nums:
        return (0,)
    return tuple(int(n) for n in nums)


def is_newer_version(latest: str, current: str = __version__) -> bool:
    """Return True if latest is strictly greater than current."""
    lat = list(parse_version(latest))
    cur = list(parse_version(current))
    max_len = max(len(lat), len(cur))
    lat.extend([0] * (max_len - len(lat)))
    cur.extend([0] * (max_len - len(cur)))
    return tuple(lat) > tuple(cur)


def get_download_directory() -> Path:
    """Return the folder where the downloaded new .exe should be saved."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    # When running from source, save into project dist/ (creating it if needed)
    dist_dir = Path(__file__).resolve().parents[2] / "dist"
    dist_dir.mkdir(parents=True, exist_ok=True)
    return dist_dir


def check_for_update(
    current_version: str = __version__,
    timeout: int = 10,
) -> Optional[ReleaseInfo]:
    """Check GitHub Releases for a version newer than current_version.

    Returns ReleaseInfo if an update is available, or None if already up-to-date
    or if the network/GitHub API is unreachable.
    """
    try:
        resp = requests.get(
            LATEST_RELEASE_API,
            headers={
                "Accept": "application/vnd.github+json",
                "User-Agent": f"MetalstormLiveTracker/{current_version}",
            },
            timeout=timeout,
        )
        if not resp.ok:
            return None
        data = resp.json()
    except Exception:
        return None

    tag_name = str(data.get("tag_name") or "").strip()
    if not tag_name or not is_newer_version(tag_name, current_version):
        return None

    version_clean = tag_name.lstrip("vV")
    assets = data.get("assets") or []
    exe_asset = None
    for asset in assets:
        if isinstance(asset, dict) and str(asset.get("name", "")).lower().endswith(".exe"):
            exe_asset = asset
            break

    return ReleaseInfo(
        version=version_clean,
        tag_name=tag_name,
        title=str(data.get("name") or f"Version {tag_name}"),
        notes=str(data.get("body") or "").strip(),
        html_url=str(data.get("html_url") or f"https://github.com/{GITHUB_OWNER}/{GITHUB_REPO}/releases/latest"),
        asset_name=str(exe_asset.get("name")) if exe_asset else None,
        asset_download_url=str(exe_asset.get("browser_download_url")) if exe_asset else None,
        asset_size_bytes=int(exe_asset.get("size") or 0) if exe_asset else 0,
    )


def download_release_exe(
    release: ReleaseInfo,
    dest_dir: Optional[Path] = None,
    progress_cb: Optional[Callable[[int, int], None]] = None,
    cancel_check: Optional[Callable[[], bool]] = None,
) -> Path:
    """Stream the release .exe into dest_dir without deleting any existing .exe.

    Writes to a .part file first and atomically renames on completion.
    """
    if not release.asset_download_url:
        raise RuntimeError("No .exe asset is attached to this GitHub release.")

    target_dir = Path(dest_dir) if dest_dir is not None else get_download_directory()
    target_dir.mkdir(parents=True, exist_ok=True)

    filename = release.asset_name or f"MetalstormLiveTracker_v{release.version}.exe"
    # Ensure version is present in the saved filename if the uploaded asset omitted it
    if f"v{release.version}" not in filename.lower() and release.version not in filename:
        stem = Path(filename).stem
        filename = f"{stem}_v{release.version}.exe"

    final_path = target_dir / filename
    part_path = target_dir / f"{filename}.part"

    try:
        with requests.get(
            release.asset_download_url,
            headers={"User-Agent": f"MetalstormLiveTracker/{__version__}"},
            stream=True,
            timeout=30,
        ) as resp:
            resp.raise_for_status()
            total = int(resp.headers.get("content-length") or release.asset_size_bytes or 0)
            downloaded = 0

            with part_path.open("wb") as fh:
                for chunk in resp.iter_content(chunk_size=65536):
                    if cancel_check and cancel_check():
                        raise InterruptedError("Download cancelled by user.")
                    if not chunk:
                        continue
                    fh.write(chunk)
                    downloaded += len(chunk)
                    if progress_cb:
                        progress_cb(downloaded, total)

        if part_path.stat().st_size == 0:
            raise RuntimeError("Downloaded file was empty.")

        part_path.replace(final_path)
        return final_path
    except Exception:
        part_path.unlink(missing_ok=True)
        raise


_VERSIONED_EXE_RE = re.compile(r"^MetalstormLiveTracker_v(\d+(?:\.\d+)*)\.exe$", re.IGNORECASE)


def cleanup_old_executables(
    exe_dir: Optional[Path] = None,
    current_exe: Optional[Path] = None,
    current_version: str = __version__,
    retries: int = 4,
    retry_delay: float = 0.4,
) -> List[str]:
    """Delete older MetalstormLiveTracker*.exe files in the same directory on startup.

    Safety rules:
    - Only runs automatically when frozen (unless exe_dir is explicitly passed for tests).
    - Never deletes the currently running executable.
    - Never deletes newer versions (only strictly older versioned exes or the legacy unversioned exe).
    """
    if exe_dir is None:
        if not getattr(sys, "frozen", False):
            return []
        current_exe = Path(sys.executable).resolve()
        exe_dir = current_exe.parent
    else:
        exe_dir = Path(exe_dir)
        current_exe = Path(current_exe).resolve() if current_exe is not None else None

    if not exe_dir.exists():
        return []

    deleted: List[str] = []
    for item in exe_dir.iterdir():
        if not item.is_file():
            continue
        if current_exe is not None and item.resolve() == current_exe:
            continue

        name_lower = item.name.lower()
        is_old = False
        if name_lower == "metalstormlivetracker.exe":
            is_old = True
        else:
            m = _VERSIONED_EXE_RE.match(item.name)
            if m and is_newer_version(current_version, m.group(1)):
                is_old = True

        if not is_old:
            continue

        for attempt in range(max(1, retries)):
            try:
                item.unlink()
                deleted.append(item.name)
                break
            except OSError:
                if attempt + 1 < retries:
                    time.sleep(retry_delay)

    return deleted
