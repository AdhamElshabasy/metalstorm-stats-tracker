"""Per-data-folder single-instance guard using QLockFile + QLocalServer.

Prevents multiple instances of the app from sharing the same `data/` folder
concurrently (which could corrupt or overwrite session/history/settings JSON).
When a second instance starts in the same folder, it signals the running
instance to raise and focus its window, then exits cleanly.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Callable, Optional

from PyQt6.QtCore import QLockFile
from PyQt6.QtNetwork import QLocalServer, QLocalSocket

_active_guards: list["SingleInstanceGuard"] = []


def release_active_instance_lock() -> None:
    """Release any active instance locks in this process (e.g. before updater handoff)."""
    for guard in list(_active_guards):
        guard.release()


class SingleInstanceGuard:
    """Enforces a single running app instance per `data/` directory."""

    def __init__(self, data_dir: Path) -> None:
        self.data_dir = Path(data_dir).resolve()
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.lock_path = self.data_dir / ".app.lock"
        digest = hashlib.sha256(str(self.data_dir).lower().encode("utf-8")).hexdigest()[:16]
        self.server_name = f"MetalstormLiveTracker_{digest}"

        self._lock = QLockFile(str(self.lock_path))
        self._lock.setStaleLockTime(0)
        self._locked = False
        self._server: Optional[QLocalServer] = None
        self._on_activate: Optional[Callable[[], None]] = None

    def acquire(self, timeout_ms: int = 150) -> bool:
        """Try to acquire the per-folder lock. Returns True if this is the primary instance."""
        if self._locked:
            return True
        if self._lock.tryLock(timeout_ms):
            self._locked = True
            if self not in _active_guards:
                _active_guards.append(self)
            return True
        return False

    def start_server(self, on_activate: Callable[[], None]) -> bool:
        """Listen for activation pings from blocked secondary launches."""
        self._on_activate = on_activate
        QLocalServer.removeServer(self.server_name)
        server = QLocalServer()
        if not server.listen(self.server_name):
            return False
        server.newConnection.connect(self._handle_connection)
        self._server = server
        return True

    def _handle_connection(self) -> None:
        if self._server is None:
            return
        while self._server.hasPendingConnections():
            sock = self._server.nextPendingConnection()
            if sock is not None:
                sock.waitForReadyRead(100)
                sock.readAll()
                sock.disconnectFromServer()
                sock.deleteLater()
        if self._on_activate is not None:
            self._on_activate()

    def notify_existing(self, timeout_ms: int = 400) -> bool:
        """Signal the running instance in the same folder to bring its window to the front."""
        sock = QLocalSocket()
        sock.connectToServer(self.server_name)
        if not sock.waitForConnected(timeout_ms):
            return False
        sock.write(b"ACTIVATE")
        sock.flush()
        sock.waitForBytesWritten(timeout_ms)
        sock.disconnectFromServer()
        return True

    def release(self) -> None:
        """Stop the local activation server and release the lock file (idempotent)."""
        if self._server is not None:
            try:
                self._server.close()
            except Exception:
                pass
            self._server = None
        if self._locked:
            try:
                self._lock.unlock()
            except Exception:
                pass
            self._locked = False
        if self in _active_guards:
            _active_guards.remove(self)
