"""Futuristic aircraft art showcase, thumbnails, and win/loss form pip widgets."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QLinearGradient, QPainter, QPen, QPixmap, QRadialGradient
from PyQt6.QtWidgets import QLabel, QSizePolicy, QWidget

_PIXMAP_CACHE: Dict[str, QPixmap] = {}


def load_plane_pixmap(image_path: Optional[Path]) -> Optional[QPixmap]:
    """Load and cache a high-resolution aircraft QPixmap from disk."""
    if image_path is None:
        return None
    key = str(image_path)
    if key in _PIXMAP_CACHE:
        return _PIXMAP_CACHE[key]
    if not image_path.exists():
        return None
    pm = QPixmap(key)
    if pm.isNull():
        return None
    _PIXMAP_CACHE[key] = pm
    return pm


class AircraftArtFrame(QWidget):
    """High-resolution aircraft render framed with HUD scanlines and cyan corner reticles."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._pixmap: Optional[QPixmap] = None
        self._placeholder = "SELECT AIRCRAFT"
        self.setMinimumHeight(180)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_aircraft(
        self,
        image_path: Optional[Path],
        fallback_label: str = "NO IMAGE",
    ) -> None:
        self._pixmap = load_plane_pixmap(image_path)
        self._placeholder = fallback_label
        self.update()

    def paintEvent(self, event: Any) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        w, h = self.width(), self.height()
        rect = QRectF(0.5, 0.5, w - 1.0, h - 1.0)

        # Radial dark cockpit spotlight background
        rad = QRadialGradient(QPointF(w * 0.5, h * 0.25), max(w, h) * 0.72)
        rad.setColorAt(0.0, QColor("#12283a"))
        rad.setColorAt(0.75, QColor("#080e15"))
        rad.setColorAt(1.0, QColor("#060a10"))
        painter.setBrush(rad)
        painter.setPen(QPen(QColor("#28394c"), 1.0))
        painter.drawRoundedRect(rect, 8.0, 8.0)

        # Subtle HUD scanlines
        scan_pen = QPen(QColor(90, 217, 255, 11), 1.0)
        painter.setPen(scan_pen)
        for y in range(4, h - 4, 5):
            painter.drawLine(4, y, w - 4, y)

        # Subtle vertical grid lines
        grid_pen = QPen(QColor(90, 217, 255, 9), 1.0)
        painter.setPen(grid_pen)
        for x in range(28, w - 8, 36):
            painter.drawLine(x, 4, x, h - 4)

        # Draw high-res aircraft image centered with smooth scaling
        if self._pixmap is not None and not self._pixmap.isNull():
            pad = 14
            avail_w = max(10, w - pad * 2)
            avail_h = max(10, h - pad * 2)
            scaled = self._pixmap.scaled(
                avail_w,
                avail_h,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            px = (w - scaled.width()) // 2
            py = (h - scaled.height()) // 2
            painter.drawPixmap(px, py, scaled)
        else:
            painter.setPen(QColor("#5c6a7e"))
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, self._placeholder)

        # 4 glowing cyan HUD corner brackets
        b = 11.0
        m = 7.0
        bracket_pen = QPen(QColor(90, 217, 255, 165), 1.5)
        painter.setPen(bracket_pen)
        # Top-left
        painter.drawLine(QPointF(m, m), QPointF(m + b, m))
        painter.drawLine(QPointF(m, m), QPointF(m, m + b))
        # Top-right
        painter.drawLine(QPointF(w - m, m), QPointF(w - m - b, m))
        painter.drawLine(QPointF(w - m, m), QPointF(w - m, m + b))
        # Bottom-left
        painter.drawLine(QPointF(m, h - m), QPointF(m + b, h - m))
        painter.drawLine(QPointF(m, h - m), QPointF(m, h - m - b))
        # Bottom-right
        painter.drawLine(QPointF(w - m, h - m), QPointF(w - m - b, h - m))
        painter.drawLine(QPointF(w - m, h - m), QPointF(w - m, h - m - b))


class AircraftThumbnail(QLabel):
    """Compact high-res aircraft thumbnail for fleet & catalog cards."""

    def __init__(
        self,
        image_path: Optional[Path],
        fallback_text: str = "",
        width: int = 86,
        height: int = 48,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.setFixedSize(width, height)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet(
            "background-color: #09121c; border: 1px solid #233547; border-radius: 6px; padding: 2px;"
        )
        pm = load_plane_pixmap(image_path)
        if pm is not None and not pm.isNull():
            scaled = pm.scaled(
                width - 6,
                height - 6,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self.setPixmap(scaled)
        else:
            self.setText(fallback_text[:6].upper())
            self.setStyleSheet(
                "background-color: #09121c; border: 1px solid #233547; border-radius: 6px;"
                "color: #5c6a7e; font-family: Consolas, monospace; font-size: 10px; font-weight: 700;"
            )


class FormPipsWidget(QWidget):
    """Recent 20-match win/loss form pip bar (oldest on left -> latest match on right)."""

    def __init__(self, games: Optional[List[bool]] = None, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._games: List[bool] = list(games or [])
        self.setFixedHeight(14)
        self.setMinimumWidth(120)
        self.setToolTip("Recent matches (oldest on left → latest match on right)")

    def set_games(self, games: List[bool]) -> None:
        self._games = list(games or [])
        self.update()

    def chronological_games(self) -> List[bool]:
        """Return up to 20 games ordered oldest -> newest (Starform API returns newest-first)."""
        return list(reversed(self._games[:20]))

    def paintEvent(self, event: Any) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if not self._games:
            painter.setPen(QColor("#55667a"))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, "No recent matches")
            return

        pip_w = 9
        pip_h = 11
        gap = 3
        x = 0
        y = (self.height() - pip_h) // 2
        ordered = self.chronological_games()
        for idx, won in enumerate(ordered):
            rect = QRectF(x, y, pip_w, pip_h)
            if won:
                grad = QLinearGradient(x, y, x, y + pip_h)
                grad.setColorAt(0.0, QColor("#63e6a0"))
                grad.setColorAt(1.0, QColor("#31b96b"))
                painter.setBrush(grad)
            else:
                painter.setBrush(QColor("#4a242d"))
            # Subtle bright outline on the rightmost pip to highlight the latest match
            if idx == len(ordered) - 1:
                painter.setPen(QPen(QColor("#e9f2fb"), 1.0))
            else:
                painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(rect, 2.0, 2.0)
            x += pip_w + gap
