"""Animated KPI and aircraft highlight card widgets."""

from __future__ import annotations

from typing import Callable, Optional

from PyQt6.QtCore import QEasingCurve, QVariantAnimation
from PyQt6.QtWidgets import QFrame, QLabel, QSizePolicy, QVBoxLayout, QWidget


class KpiCard(QFrame):
    """KPI stat card with smooth ease-out number roll-up animation."""

    def __init__(self, title: str, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("KpiCard")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._last_numeric: Optional[float] = None
        self._anim: Optional[QVariantAnimation] = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(4)

        self.title_lbl = QLabel(title)
        self.title_lbl.setObjectName("KpiTitle")
        layout.addWidget(self.title_lbl)

        self.value_lbl = QLabel("—")
        self.value_lbl.setObjectName("KpiValue")
        layout.addWidget(self.value_lbl)

        self.delta_lbl = QLabel(" ")
        self.delta_lbl.setObjectName("KpiDeltaNeutral")
        layout.addWidget(self.delta_lbl)

    def set_data(self, value: str, delta_text: str = "", delta_sign: int = 0) -> None:
        if self._anim is not None:
            self._anim.stop()
        self._last_numeric = None
        self.value_lbl.setText(value)
        self._apply_delta(delta_text, delta_sign)

    def animate_number(
        self,
        target: float,
        fmt: Callable[[float], str],
        delta_text: str = "",
        delta_sign: int = 0,
    ) -> None:
        """Smoothly roll the displayed number from its previous value to target."""
        start = 0.0 if self._last_numeric is None else self._last_numeric
        self._last_numeric = float(target)
        self._apply_delta(delta_text, delta_sign)

        if self._anim is not None:
            self._anim.stop()

        if abs(target - start) < 1e-6:
            self.value_lbl.setText(fmt(target))
            return

        anim = QVariantAnimation(self)
        anim.setDuration(550)
        anim.setStartValue(float(start))
        anim.setEndValue(float(target))
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.valueChanged.connect(lambda v: self.value_lbl.setText(fmt(float(v))))
        anim.start()
        self._anim = anim

    def _apply_delta(self, delta_text: str, delta_sign: int) -> None:
        self.delta_lbl.setText(delta_text or " ")
        if delta_sign > 0:
            self.delta_lbl.setObjectName("KpiDeltaPositive")
        elif delta_sign < 0:
            self.delta_lbl.setObjectName("KpiDeltaNegative")
        else:
            self.delta_lbl.setObjectName("KpiDeltaNeutral")
        self.delta_lbl.style().unpolish(self.delta_lbl)
        self.delta_lbl.style().polish(self.delta_lbl)


class HighlightCard(QFrame):
    """Spotlight card displaying a top-performing aircraft metric."""

    def __init__(self, label: str, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("HighlightCard")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(4)

        self.tag_lbl = QLabel(label)
        self.tag_lbl.setObjectName("KpiTitle")
        layout.addWidget(self.tag_lbl)

        self.plane_lbl = QLabel("—")
        self.plane_lbl.setStyleSheet("font-size: 16px; font-weight: 700; color: #38bdf8;")
        layout.addWidget(self.plane_lbl)

        self.metric_lbl = QLabel("—")
        self.metric_lbl.setStyleSheet("font-size: 13px; color: #cbd5e1;")
        layout.addWidget(self.metric_lbl)

    def set_highlight(self, plane_name: str, metric: str) -> None:
        self.plane_lbl.setText(plane_name)
        self.metric_lbl.setText(metric)
