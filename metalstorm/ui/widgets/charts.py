"""Custom QPainter glowing HUD charts: Trend Progression Chart & 5-Axis Radar Compare Chart."""

from __future__ import annotations

import math
from typing import Any, List, Optional, Tuple

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF
from PyQt6.QtWidgets import QSizePolicy, QWidget


class TrendChartWidget(QWidget):
    """Glowing cyan line & area progression chart for tracking stats over time."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._points: List[Tuple[str, float]] = []
        self._unit = ""
        self._color = QColor("#22d3ee")
        self.setMinimumHeight(230)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_series(self, points: List[Tuple[str, float]], unit: str = "", color: str = "#22d3ee") -> None:
        self._points = list(points)
        self._unit = unit
        self._color = QColor(color)
        self.update()

    def paintEvent(self, event: Any) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        p.fillRect(0, 0, w, h, QColor("#070b11"))

        # Subtle border
        p.setPen(QPen(QColor("#142535"), 1.0))
        p.drawRoundedRect(QRectF(0.5, 0.5, w - 1, h - 1), 8, 8)

        if not self._points:
            p.setPen(QColor("#7f99b0"))
            p.setFont(QFont("Segoe UI", 11))
            p.drawText(
                QRectF(0, 0, w, h),
                Qt.AlignmentFlag.AlignCenter,
                "Refresh your stats across matches to build your progression timeline.",
            )
            return

        pad_l, pad_r, pad_t, pad_b = 58, 22, 24, 34
        plot_w = max(40, w - pad_l - pad_r)
        plot_h = max(40, h - pad_t - pad_b)

        vals = [v for _, v in self._points]
        min_v = min(vals)
        max_v = max(vals)
        if abs(max_v - min_v) < 1e-6:
            min_v = max(0.0, min_v - 5.0)
            max_v = max_v + 5.0
        else:
            margin = (max_v - min_v) * 0.14
            min_v = max(0.0, min_v - margin)
            max_v = max_v + margin

        # Horizontal grid lines + Y labels
        grid_font = QFont("Segoe UI", 9)
        p.setFont(grid_font)
        for i in range(5):
            frac = i / 4.0
            y = pad_t + plot_h * (1.0 - frac)
            val = min_v + (max_v - min_v) * frac
            p.setPen(QPen(QColor(34, 211, 238, 22), 1.0, Qt.PenStyle.DashLine))
            p.drawLine(QPointF(pad_l, y), QPointF(pad_l + plot_w, y))

            label = f"{val:,.1f}{self._unit}" if self._unit == "%" else f"{int(round(val)):,}"
            p.setPen(QColor("#8aa2b8"))
            p.drawText(QRectF(4, y - 9, pad_l - 10, 18), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, label)

        # Compute screen coordinates
        coords: List[QPointF] = []
        n = len(self._points)
        for i, (_, val) in enumerate(self._points):
            x = pad_l + (plot_w * 0.5 if n == 1 else (plot_w * i) / (n - 1))
            y = pad_t + plot_h * (1.0 - (val - min_v) / (max_v - min_v))
            coords.append(QPointF(x, y))

        # Filled gradient area under curve
        if len(coords) >= 2:
            area = QPainterPath()
            area.moveTo(coords[0].x(), pad_t + plot_h)
            for pt in coords:
                area.lineTo(pt)
            area.lineTo(coords[-1].x(), pad_t + plot_h)
            area.closeSubpath()

            grad = QLinearGradient(0, pad_t, 0, pad_t + plot_h)
            grad.setColorAt(0.0, QColor(self._color.red(), self._color.green(), self._color.blue(), 85))
            grad.setColorAt(1.0, QColor(self._color.red(), self._color.green(), self._color.blue(), 0))
            p.fillPath(area, grad)

            # Glowing line
            p.setPen(QPen(QColor(self._color.red(), self._color.green(), self._color.blue(), 70), 5.0))
            for i in range(len(coords) - 1):
                p.drawLine(coords[i], coords[i + 1])

            p.setPen(QPen(self._color, 2.2))
            for i in range(len(coords) - 1):
                p.drawLine(coords[i], coords[i + 1])

        # Data nodes
        for pt in coords:
            p.setBrush(QColor("#070b11"))
            p.setPen(QPen(self._color, 2.0))
            p.drawEllipse(pt, 4.0, 4.0)

        # X-axis labels (up to 6 evenly spaced, dynamically sized & non-overlapping)
        p.setPen(QColor("#8aa2b8"))
        fm = QFontMetrics(grid_font)
        step = max(1, (n - 1) // 5) if n > 1 else 1
        shown = sorted(set(range(0, n, step)) | {n - 1})

        # Compute clamped label rect for each candidate index
        def _label_rect(idx: int) -> Tuple[float, float, str]:
            lbl = self._points[idx][0]
            lbl_w = float(fm.horizontalAdvance(lbl) + 10)
            rx = max(4.0, min(w - lbl_w - 4.0, coords[idx].x() - lbl_w / 2.0))
            return rx, lbl_w, lbl

        last_rx, last_w, last_lbl = _label_rect(shown[-1])
        prev_right = -1e9
        for i, idx in enumerate(shown):
            rx, lbl_w, lbl = _label_rect(idx)
            is_last = i == len(shown) - 1
            if not is_last:
                if rx < prev_right + 6.0:
                    continue
                if rx + lbl_w + 6.0 > last_rx:
                    continue
            elif rx < prev_right + 6.0 and len(shown) > 1:
                continue
            p.drawText(QRectF(rx, pad_t + plot_h + 6, lbl_w, 20), Qt.AlignmentFlag.AlignCenter, lbl)
            prev_right = rx + lbl_w


class RadarCompareChart(QWidget):
    """5-axis Telemetry Radar Chart comparing Plane A (Cyan) vs Plane B (Magenta)."""

    AXES = ["HULL / HP", "TOP SPEED", "AGILITY", "ACCEL", "TURN RATE"]

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._a_vals: List[float] = [0.0] * 5
        self._b_vals: List[float] = [0.0] * 5
        self._a_name = "Plane A"
        self._b_name = "Plane B"
        self.setMinimumSize(300, 300)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def set_comparison(
        self,
        a_name: str,
        a_vals: List[float],
        b_name: str,
        b_vals: List[float],
    ) -> None:
        self._a_name = a_name
        self._a_vals = [max(0.05, min(1.0, v)) for v in a_vals]
        self._b_name = b_name
        self._b_vals = [max(0.05, min(1.0, v)) for v in b_vals]
        self.update()

    def paintEvent(self, event: Any) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        p.fillRect(0, 0, w, h, QColor("#070b11"))

        cx, cy = w / 2.0, h / 2.0 + 4.0
        radius = min(w, h) * 0.34
        n = len(self.AXES)

        def axis_pt(idx: int, frac: float) -> QPointF:
            angle = math.radians(-90 + (360.0 * idx) / n)
            return QPointF(cx + radius * frac * math.cos(angle), cy + radius * frac * math.sin(angle))

        # Concentric pentagon grid rings
        for ring in (0.25, 0.5, 0.75, 1.0):
            poly = QPolygonF([axis_pt(i, ring) for i in range(n)])
            p.setPen(QPen(QColor(34, 211, 238, 45 if ring == 1.0 else 28), 1.0, Qt.PenStyle.DashLine))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPolygon(poly)

        # Spokes & axis labels
        p.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        for i, label in enumerate(self.AXES):
            end = axis_pt(i, 1.0)
            p.setPen(QPen(QColor(34, 211, 238, 35), 1.0))
            p.drawLine(QPointF(cx, cy), end)

            lpt = axis_pt(i, 1.26)
            p.setPen(QColor("#8eb5c9"))
            p.drawText(QRectF(lpt.x() - 48, lpt.y() - 10, 96, 20), Qt.AlignmentFlag.AlignCenter, label)

        # Draw Plane A (Cyan)
        self._draw_series(p, self._a_vals, QColor("#22d3ee"), axis_pt)
        # Draw Plane B (Magenta)
        self._draw_series(p, self._b_vals, QColor("#f43f8e"), axis_pt)

    @staticmethod
    def _draw_series(p: QPainter, values: List[float], color: QColor, axis_pt) -> None:
        if len(values) != 5:
            return
        poly = QPolygonF([axis_pt(i, values[i]) for i in range(5)])
        p.setBrush(QColor(color.red(), color.green(), color.blue(), 52))
        p.setPen(QPen(color, 2.2))
        p.drawPolygon(poly)
        p.setBrush(color)
        for i in range(5):
            p.drawEllipse(axis_pt(i, values[i]), 3.0, 3.0)
