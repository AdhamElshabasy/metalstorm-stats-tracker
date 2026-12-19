# Metalstorm Live Stats Tracker

A modular Python desktop GUI app (`PyQt6`) that logs into [playmetalstorm.com](https://playmetalstorm.com) using your Starform ID **email + OTP**, persists your session across restarts, and tracks your real-time Metalstorm progress with tactical HUD animations.

## Project Structure

```text
├── main.py                          # Application entry point
├── requirements.txt                 # Python dependencies
├── session.json                     # Local persisted auth session (auto-created, gitignored)
├── metalstorm/
│   ├── core/
│   │   ├── catalog.py               # Aircraft metadata & family -> vehicle config IDs
│   │   ├── models.py                # Dataclasses (AircraftStat, AccountStats) & exceptions
│   │   ├── session.py               # Token persistence & expiration checks
│   │   └── client.py                # Starform OTP auth, token refresh & stats API client
│   └── ui/
│       ├── styles.py                # Dark tactical aviation QSS theme
│       ├── workers.py               # Non-blocking ApiWorker (QThread)
│       ├── main_window.py           # Main dashboard window
│       ├── dialogs/
│       │   └── otp_login.py         # Email + OTP pop-up dialog
│       └── widgets/
│           ├── animations.py        # 60fps RadarWidget & HUD ScanProgressBar
│           ├── cards.py             # Animated KpiCard & HighlightCard
│           └── table_items.py       # Numeric-aware SortableItem
└── tests/
    └── test_app.py                  # Automated unit & headless GUI test suite
```

## Running the App

```powershell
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

This builds `dist\MetalstormLiveTracker.exe` — a single standalone Windows executable with all 45 high-resolution aircraft renders, specs, icon, and PyQt6 bundled inside (no Python installation required on the target PC). Your login session is persisted automatically next to the `.exe` (or in `%LOCALAPPDATA%\MetalstormLiveTracker\session.json` if the `.exe` is in a read-only folder).
