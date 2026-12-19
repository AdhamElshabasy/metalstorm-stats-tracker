# Metalstorm Live Hangar & Stats Tracker

A modular, futuristic PyQt6 desktop app for **Metalstorm** (`playmetalstorm.com`) featuring Starform ID **Email + OTP** login, multi-account switching, persistent local sessions, offline progression analytics, an interactive aircraft comparator with Lv. 1–20 upgrade sliders, and a full 45-aircraft catalog with high-resolution renders.

---

## Features

- **Email + OTP Login & Smart Auto-Refresh**:
  - Logs directly into `playmetalstorm.com` using your Starform ID email and a pop-up OTP window.
  - Persists your 6-hour access token and 14-day refresh token locally, with a live ticking **`HH:MM:SS`** session countdown in the header.
  - When the 6-hour access token expires, the next refresh silently renews your session using the 14-day refresh token — **no OTP needed**.
- **Multi-Account / Alt Account Switcher**:
  - Switch between multiple Metalstorm accounts from the top header dropdown, or click **`+ Account`** to sign into additional alt accounts (`data/session.json`, `data/session_1.json`, `data/session_2.json`, ...).
  - Each account keeps its own separate live session deltas and offline stats history.
- **Your Fleet (`☰ List` & `⊞ Cards` Views + High-Res Inspector)**:
  - Toggle between compact horizontal tactical rows and 2-column HUD corner-bracket cards, with inline Win Rate bars, `MAX PEAK` / `▼N` trophy deltas, magenta MVPs, and **Last 20 Match** green/red win-loss form pips.
  - Click any jet to inspect its high-resolution render, live service record, flight telemetry, traits, and armament loadout.
- **Full 45-Aircraft Catalog**:
  - Browse, search, filter (All / Owned / Locked, Role), and sort every aircraft in Metalstorm in **`☰ List`** or **`⊞ Cards`** view with high-resolution renders, Hangar Level badges, specs, and weapons.
- **Career Cards with Vector HUD Logos & Mode Filters**:
  - Grouped HUD stat cards with custom vector logos per game mode and stat type, quick filter pills (`All`, `TDM`, `AS`, `PT`, `Overall`, `Hangar`, etc.), and an **Aircraft Unlock Roadmap**.
- **Offline Stats History & Progression Analytics**:
  - Automatically saves deduplicated snapshots per account (`data/history.json`, `data/history_1.json`, ...).
  - Glowing progression chart (`Total Trophies`, `Win Rate %`, `Total Matches`, `Total MVPs`), tracked gains, **Top Rising Aircraft**, and full snapshot timeline table.
- **Aircraft Compare with Lv. 1–20 Upgrade Sliders & 5-Axis Radar**:
  - Compare any two jets side-by-side with high-resolution renders, a live **5-Axis Telemetry Radar Chart** (`HULL / HP`, `TOP SPEED`, `AGILITY`, `ACCEL`, `TURN RATE`), independent **Level 1–20 upgrade sliders** (`L1 · S8 · P12 · M16 · M20` milestones, **`⚡ MAX OUT`**, **`MY LV.#`**), real-time scaled Health & weapon damage, and **`⇄ Swap`**.
- **Built-In GitHub Update Checker**:
  - Checks GitHub Releases on startup and prompts when a newer version is available, streaming the versioned `.exe` directly into the same folder with a live progress bar while keeping your old `.exe` untouched.
- **Persistent UI Settings & Automatic `data/` Migration**:
  - All user files (`session*.json`, `history*.json`, `active_session.json`, `settings.json`) are stored neatly inside `data/` next to the `.exe` (or in `%LOCALAPPDATA%\MetalstormLiveTracker\data` if run from a read-only directory).
  - Legacy root-level JSON files from older versions are silently migrated into `data/` on startup.
  - Remembers your chosen List/Card view modes and Compare aircraft & levels in `data/settings.json`.

---

## Project Structure

```text
├── main.py                              # Application entry point
├── build_exe.ps1                        # Builds versioned standalone Windows .exe
├── requirements.txt                     # Python dependencies (PyQt6, requests)
├── data/                                # Local user data (auto-created, gitignored)
│   ├── session.json / session_N.json    # Saved auth tokens per account slot
│   ├── history.json / history_N.json    # Offline stats history per account slot
│   ├── active_session.json              # Last selected account slot
│   └── settings.json                    # Saved UI preferences
├── metalstorm/
│   ├── __init__.py                      # Package version (__version__)
│   ├── assets/
│   │   ├── app_icon.ico                 # Custom tactical HUD radar icon
│   │   ├── aircraft_specs.json          # Full flight & weapon specs for all 45 jets
│   │   └── planes/*.webp                # High-resolution aircraft renders
│   ├── core/
│   │   ├── catalog.py                   # Aircraft metadata & Lv.1–20 scaling engine
│   │   ├── client.py                    # Starform OTP auth, token refresh & stats API
│   │   ├── history.py                   # Per-account offline snapshot history store
│   │   ├── models.py                    # Domain dataclasses & per-mode career grouping
│   │   ├── session.py                   # Multi-account SessionManager & data/ migration
│   │   ├── settings.py                  # Persistent UI preferences store
│   │   └── updater.py                   # GitHub Releases update checker & downloader
│   └── ui/
│       ├── main_window.py               # Main dashboard window
│       ├── styles.py                    # Unified obsidian cyber-HUD QSS theme
│       ├── workers.py                   # Non-blocking ApiWorker (QThread)
│       ├── dialogs/
│       │   ├── otp_login.py             # Email + OTP login pop-up
│       │   └── update_dialog.py         # Update Available pop-up with progress bar
│       ├── views/
│       │   ├── fleet_view.py            # Your Fleet (List/Card toggle + form pips)
│       │   ├── catalog_view.py          # Full 45-Aircraft Catalog (List/Card toggle)
│       │   ├── career_cards_view.py     # Career Cards with HUD logos & mode filters
│       │   ├── analytics_view.py        # History & Analytics progression dashboard
│       │   └── compare_view.py          # Side-by-side Compare with Lv.1–20 sliders
│       └── widgets/
│           ├── aircraft_art.py          # HUD scanline art frame, thumbnails, form pips
│           ├── aircraft_inspector.py    # Right-side aircraft dossier panel
│           ├── animations.py            # 60fps RadarWidget & HUD ScanProgressBar
│           ├── cards.py                 # Animated KPI roll-up & highlight cards
│           ├── charts.py                # TrendChartWidget & 5-axis RadarCompareChart
│           ├── hud_icons.py             # Crisp vector QPainter HUD icons & corner frames
│           └── table_items.py           # Numeric-aware SortableItem
└── tests/
    └── test_app.py                      # Automated unit & headless PyQt6 GUI tests
```

---

## Running from Source

```powershell
pip install -r requirements.txt
python main.py
```

## Running Tests

```powershell
python -m unittest discover -s tests -v
```

## Building the Standalone Windows `.exe`

```powershell
.\build_exe.ps1
```

This builds `dist\MetalstormLiveTracker_v<version>.exe` — a single standalone Windows executable with PyQt6, SSL certs, the custom icon, and all 45 high-resolution aircraft renders bundled inside (no Python installation required on the target PC).

---

## Privacy & Antivirus Note

- **100% Local & Offline Data**: All sessions, progression history, and settings stay strictly on your PC inside `data/`. The app only connects to `playmetalstorm.com` (for login and stats) and GitHub Releases (for update checks). Never share your `session*.json` files.
- **Unsigned Open-Source Build**: Because the release `.exe` is an unsigned PyInstaller open-source executable, Windows SmartScreen or 1–2 heuristic scanners may show a generic false positive. You can inspect the full source code here or build it yourself using `.\build_exe.ps1`.
