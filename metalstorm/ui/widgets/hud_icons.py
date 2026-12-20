"""Crisp vector QPainter HUD icons for game modes, combat stats, and tactical badges."""

from __future__ import annotations

import math
from typing import Any, Optional

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QPainter, QPen, QPolygonF
from PyQt6.QtWidgets import QFrame, QWidget


def icon_kind_for_section(title: str) -> tuple[str, str]:
    """Return (icon_kind, hex_color) for a Career Card section title."""
    t = title.lower()
    if "priority" in t or "target" in t:
        return ("bullseye", "#f59e0b")
    if "air superiority" in t or "superiority" in t or "control" in t:
        return ("crown", "#22c55e")
    if "deathmatch" in t or "tdm" in t:
        return ("crosshair", "#22d3ee")
    if "elimination" in t:
        return ("shield", "#f43f8e")
    if "overall" in t:
        return ("globe", "#38e8ff")
    if "combat" in t or "performance" in t:
        return ("bolt", "#22d3ee")
    if "hangar" in t or "progression" in t:
        return ("hangar", "#f5c542")
    if "pilot" in t or "account" in t:
        return ("pilot", "#38e8ff")
    return ("telemetry", "#38e8ff")


def icon_kind_for_stat(label: str) -> tuple[str, str]:
    """Return (icon_kind, hex_color) for an individual Career stat tile."""
    t = label.lower()
    if "trophy" in t or "trophies" in t or "peak" in t:
        return ("trophy", "#f5c542")
    if "mvp" in t:
        return ("star", "#f43f8e")
    if "win" in t or "victor" in t:
        return ("shield", "#22c55e")
    if "kill" in t or "destroy" in t or "damage" in t:
        return ("bullseye", "#f97316")
    if "assist" in t:
        return ("crosshair", "#38e8ff")
    if "death" in t or "loss" in t:
        return ("warning", "#f87171")
    if "score" in t or "point" in t or "xp" in t:
        return ("bolt", "#22d3ee")
    if "match" in t or "deploy" in t or "aircraft" in t or "jet" in t or "plane" in t:
        return ("jet", "#38e8ff")
    if "hangar" in t or "level" in t:
        return ("hangar", "#f5c542")
    if "callsign" in t or "squadron" in t or "enlisted" in t or "session" in t:
        return ("pilot", "#38e8ff")
    return ("telemetry", "#7cd4f0")


class HudIcon(QWidget):
    """Lightweight vector tactical icon rendered with QPainter (crisp at any DPI)."""

    def __init__(
        self,
        kind: str = "telemetry",
        color: str = "#22d3ee",
        size: int = 24,
        with_box: bool = True,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._kind = kind
        self._color = QColor(color)
        self._with_box = with_box
        self.setFixedSize(size, size)

    def paintEvent(self, event: Any) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        c = self._color

        if self._with_box:
            bg = QColor(c.red(), c.green(), c.blue(), 22)
            border = QColor(c.red(), c.green(), c.blue(), 95)
            p.setBrush(bg)
            p.setPen(QPen(border, 1.1))
            p.drawRoundedRect(QRectF(0.75, 0.75, w - 1.5, h - 1.5), 5.0, 5.0)

        cx, cy = w / 2.0, h / 2.0
        r = min(w, h) * (0.29 if self._with_box else 0.42)
        pen = QPen(c, 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)

        k = self._kind
        if k == "trophy":
            p.drawRoundedRect(QRectF(cx - r * 0.65, cy - r * 0.85, r * 1.3, r * 0.95), 2, 2)
            p.drawLine(QPointF(cx, cy + r * 0.1), QPointF(cx, cy + r * 0.7))
            p.drawLine(QPointF(cx - r * 0.5, cy + r * 0.75), QPointF(cx + r * 0.5, cy + r * 0.75))
            p.drawArc(QRectF(cx - r * 1.05, cy - r * 0.7, r * 0.5, r * 0.65), 90 * 16, 180 * 16)
            p.drawArc(QRectF(cx + r * 0.55, cy - r * 0.7, r * 0.5, r * 0.65), -90 * 16, 180 * 16)
        elif k == "star":
            pts = []
            for i in range(10):
                ang = math.radians(-90 + i * 36)
                rad = r if i % 2 == 0 else r * 0.44
                pts.append(QPointF(cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
            p.setBrush(QColor(c.red(), c.green(), c.blue(), 45))
            p.drawPolygon(QPolygonF(pts))
        elif k == "shield":
            poly = QPolygonF(
                [
                    QPointF(cx, cy - r),
                    QPointF(cx + r * 0.82, cy - r * 0.55),
                    QPointF(cx + r * 0.68, cy + r * 0.35),
                    QPointF(cx, cy + r),
                    QPointF(cx - r * 0.68, cy + r * 0.35),
                    QPointF(cx - r * 0.82, cy - r * 0.55),
                ]
            )
            p.setBrush(QColor(c.red(), c.green(), c.blue(), 35))
            p.drawPolygon(poly)
            # Checkmark inside
            p.drawLine(QPointF(cx - r * 0.32, cy + r * 0.02), QPointF(cx - r * 0.06, cy + r * 0.28))
            p.drawLine(QPointF(cx - r * 0.06, cy + r * 0.28), QPointF(cx + r * 0.36, cy - r * 0.26))
        elif k == "bullseye":
            p.drawEllipse(QPointF(cx, cy), r, r)
            p.drawEllipse(QPointF(cx, cy), r * 0.48, r * 0.48)
            p.setBrush(c)
            p.drawEllipse(QPointF(cx, cy), 1.4, 1.4)
        elif k == "crosshair":
            p.drawEllipse(QPointF(cx, cy), r * 0.68, r * 0.68)
            p.drawLine(QPointF(cx - r, cy), QPointF(cx - r * 0.35, cy))
            p.drawLine(QPointF(cx + r * 0.35, cy), QPointF(cx + r, cy))
            p.drawLine(QPointF(cx, cy - r), QPointF(cx, cy - r * 0.35))
            p.drawLine(QPointF(cx, cy + r * 0.35), QPointF(cx, cy + r))
        elif k == "crown":
            poly = QPolygonF(
                [
                    QPointF(cx - r * 0.85, cy + r * 0.6),
                    QPointF(cx - r * 0.95, cy - r * 0.4),
                    QPointF(cx - r * 0.35, cy + r * 0.05),
                    QPointF(cx, cy - r * 0.75),
                    QPointF(cx + r * 0.35, cy + r * 0.05),
                    QPointF(cx + r * 0.95, cy - r * 0.4),
                    QPointF(cx + r * 0.85, cy + r * 0.6),
                ]
            )
            p.setBrush(QColor(c.red(), c.green(), c.blue(), 40))
            p.drawPolygon(poly)
        elif k == "jet":
            poly = QPolygonF(
                [
                    QPointF(cx, cy - r),
                    QPointF(cx + r * 0.85, cy + r * 0.65),
                    QPointF(cx + r * 0.2, cy + r * 0.35),
                    QPointF(cx, cy + r * 0.85),
                    QPointF(cx - r * 0.2, cy + r * 0.35),
                    QPointF(cx - r * 0.85, cy + r * 0.65),
                ]
            )
            p.setBrush(QColor(c.red(), c.green(), c.blue(), 45))
            p.drawPolygon(poly)
        elif k == "bolt":
            poly = QPolygonF(
                [
                    QPointF(cx + r * 0.15, cy - r),
                    QPointF(cx - r * 0.55, cy + r * 0.08),
                    QPointF(cx + r * 0.02, cy + r * 0.08),
                    QPointF(cx - r * 0.18, cy + r),
                    QPointF(cx + r * 0.55, cy - r * 0.08),
                    QPointF(cx - r * 0.02, cy - r * 0.08),
                ]
            )
            p.setBrush(QColor(c.red(), c.green(), c.blue(), 45))
            p.drawPolygon(poly)
        elif k == "hangar":
            poly = QPolygonF(
                [
                    QPointF(cx - r, cy - r * 0.15),
                    QPointF(cx, cy - r * 0.85),
                    QPointF(cx + r, cy - r * 0.15),
                    QPointF(cx + r, cy + r * 0.8),
                    QPointF(cx - r, cy + r * 0.8),
                ]
            )
            p.drawPolygon(poly)
            p.drawRect(QRectF(cx - r * 0.38, cy + r * 0.1, r * 0.76, r * 0.7))
        elif k == "pilot":
            p.drawEllipse(QPointF(cx, cy - r * 0.35), r * 0.42, r * 0.42)
            p.drawArc(QRectF(cx - r * 0.8, cy + r * 0.15, r * 1.6, r * 1.15), 0, 180 * 16)
        elif k == "globe":
            p.drawEllipse(QPointF(cx, cy), r, r)
            p.drawEllipse(QPointF(cx, cy), r * 0.46, r)
            p.drawLine(QPointF(cx - r, cy), QPointF(cx + r, cy))
        elif k == "warning":
            poly = QPolygonF(
                [QPointF(cx, cy - r * 0.9), QPointF(cx + r * 0.9, cy + r * 0.75), QPointF(cx - r * 0.9, cy + r * 0.75)]
            )
            p.drawPolygon(poly)
            p.drawLine(QPointF(cx, cy - r * 0.25), QPointF(cx, cy + r * 0.25))
            p.drawPoint(QPointF(cx, cy + r * 0.5))
        else:
            # Telemetry pulse line
            pts = [
                QPointF(cx - r, cy + r * 0.2),
                QPointF(cx - r * 0.4, cy + r * 0.2),
                QPointF(cx - r * 0.12, cy - r * 0.75),
                QPointF(cx + r * 0.2, cy + r * 0.65),
                QPointF(cx + r * 0.5, cy - r * 0.15),
                QPointF(cx + r, cy - r * 0.15),
            ]
            for i in range(len(pts) - 1):
                p.drawLine(pts[i], pts[i + 1])


class HudCornerFrame(QFrame):
    """QFrame with subtle glowing cyan tactical corner brackets."""

    def __init__(self, accent: str = "#22d3ee", parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._accent = QColor(accent)
        self.setProperty("hudCorners", True)

    def set_accent(self, accent: str) -> None:
        self._accent = QColor(accent)
        self.update()

    def paintEvent(self, event: Any) -> None:
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        w, h = self.width(), self.height()
        b = 10.0
        m = 0.75
        pen = QPen(
            QColor(self._accent.red(), self._accent.green(), self._accent.blue(), 195),
            1.6,
            Qt.PenStyle.SolidLine,
            Qt.PenCapStyle.SquareCap,
            Qt.PenJoinStyle.MiterJoin,
        )
        p.setPen(pen)
        # Top-left
        p.drawLine(QPointF(m, m), QPointF(m + b, m))
        p.drawLine(QPointF(m, m), QPointF(m, m + b))
        # Top-right
        p.drawLine(QPointF(w - m, m), QPointF(w - m - b, m))
        p.drawLine(QPointF(w - m, m), QPointF(w - m, m + b))
        # Bottom-left
        p.drawLine(QPointF(m, h - m), QPointF(m + b, h - m))
        p.drawLine(QPointF(m, h - m), QPointF(m, h - m - b))
        # Bottom-right
        p.drawLine(QPointF(w - m, h - m), QPointF(w - m - b, h - m))
        p.drawLine(QPointF(w - m, h - m), QPointF(w - m, h - m - b))
