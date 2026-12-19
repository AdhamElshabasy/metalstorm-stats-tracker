"""Custom 60fps tactical HUD animation widgets."""

from __future__ import annotations

import math
from typing import Any, Optional

from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QConicalGradient, QLinearGradient, QPainter, QPen
from PyQt6.QtWidgets import QWidget


class RadarWidget(QWidget):
    """Smooth 60fps animated tactical aviation radar icon."""

    def __init__(self, size: int = 34, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setFixedSize(size, size)
        self._angle = 0.0
        self._mode = "offline"  # "offline", "active", "syncing"

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(16)

    def set_mode(self, mode: str) -> None:
        self._mode = mode

    def _tick(self) -> None:
        speed = 7.5 if self._mode == "syncing" else (2.4 if self._mode == "active" else 0.9)
        self._angle = (self._angle - speed) % 360.0
        self.update()

    def paintEvent(self, event: Any) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        cx, cy = w / 2.0, h / 2.0
        r = min(w, h) / 2.0 - 2.0

        if self._mode == "syncing":
            accent = QColor("#38bdf8")
        elif self._mode == "active":
            accent = QColor("#34d399")
        else:
            accent = QColor("#f59e0b")

        painter.setBrush(QColor("#09111f"))
        painter.setPen(QPen(QColor(accent.red(), accent.green(), accent.blue(), 140), 1.4))
        painter.drawEllipse(QPointF(cx, cy), r, r)

        grid_pen = QPen(QColor(accent.red(), accent.green(), accent.blue(), 55), 1.0)
        painter.setPen(grid_pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(QPointF(cx, cy), r * 0.52, r * 0.52)
        painter.drawLine(QPointF(cx - r, cy), QPointF(cx + r, cy))
        painter.drawLine(QPointF(cx, cy - r), QPointF(cx, cy + r))

        grad = QConicalGradient(QPointF(cx, cy), self._angle)
        grad.setColorAt(0.0, QColor(accent.red(), accent.green(), accent.blue(), 180))
        grad.setColorAt(0.22, QColor(accent.red(), accent.green(), accent.blue(), 35))
        grad.setColorAt(0.35, QColor(accent.red(), accent.green(), accent.blue(), 0))
        grad.setColorAt(1.0, QColor(accent.red(), accent.green(), accent.blue(), 0))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(grad)
        painter.drawEllipse(QPointF(cx, cy), r - 1.0, r - 1.0)

        rad = math.radians(-self._angle)
        ex = cx + (r - 1.0) * math.cos(rad)
        ey = cy + (r - 1.0) * math.sin(rad)
        painter.setPen(QPen(accent, 1.6))
        painter.drawLine(QPointF(cx, cy), QPointF(ex, ey))

        painter.setBrush(accent)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(QPointF(cx, cy), 2.0, 2.0)


class ScanProgressBar(QWidget):
    """Sleek animated cyan scanning beam shown while fetching live stats."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setFixedHeight(3)
        self._active = False
        self._pos = -0.25

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)

    def start(self) -> None:
        self._active = True
        self._pos = -0.25
        if not self._timer.isActive():
            self._timer.start(16)
        self.update()

    def stop(self) -> None:
        self._active = False
        self._timer.stop()
        self.update()

    def _tick(self) -> None:
        self._pos += 0.025
        if self._pos > 1.25:
            self._pos = -0.25
        self.update()

    def paintEvent(self, event: Any) -> None:
        painter = QPainter(self)
        w, h = self.width(), self.height()
        painter.fillRect(0, 0, w, h, QColor("#111827"))
        if not self._active:
            return

        beam_w = max(120.0, w * 0.28)
        cx = self._pos * w
        rect = QRectF(cx - beam_w / 2.0, 0, beam_w, h)
        grad = QLinearGradient(rect.left(), 0, rect.right(), 0)
        grad.setColorAt(0.0, QColor(56, 189, 248, 0))
        grad.setColorAt(0.5, QColor(56, 189, 248, 255))
        grad.setColorAt(1.0, QColor(56, 189, 248, 0))
        painter.fillRect(rect, grad)
