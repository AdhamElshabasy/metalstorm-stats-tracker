"""Persistent user UI preferences stored in data/settings.json."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

from metalstorm.core.session import DEFAULT_SESSION_DIR


class SettingsStore:
    """Loads and persists global app UI preferences (shared across all accounts)."""

    def __init__(self, base_dir: Path = DEFAULT_SESSION_DIR) -> None:
        self.path = Path(base_dir) / "settings.json"
        self._data: Dict[str, Any] = {}
        self.load()

    def load(self) -> None:
        self._data = {}
        if not self.path.exists():
            return
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                self._data = raw
        except Exception:
            self._data = {}

    def save(self) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(self._data, indent=2), encoding="utf-8")
        except Exception:
            pass

    def get(self, key: str, default: Any = None) -> Any:
        return self._data.get(key, default)

    def set(self, key: str, value: Any) -> None:
        self._data[key] = value
        self.save()
