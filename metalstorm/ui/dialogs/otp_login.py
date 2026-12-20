"""Email + OTP login pop-up dialog."""

from __future__ import annotations

from typing import Any, Optional

from PyQt6.QtCore import QEasingCurve, QPropertyAnimation, Qt, QTimer
from PyQt6.QtWidgets import (
    QDialog,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from metalstorm.core.client import MetalstormClient
from metalstorm.ui.widgets.animations import RadarWidget
from metalstorm.ui.workers import ApiWorker


class OtpLoginDialog(QDialog):
    """Pop-up window to enter email (if needed), send OTP, and input the OTP code."""

    def __init__(
        self,
        client: MetalstormClient,
        auto_send_otp: bool = False,
        reason_text: str = "",
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.client = client
        self._worker: Optional[ApiWorker] = None
        self._fade_anim: Optional[QPropertyAnimation] = None

        self.setWindowTitle("Metalstorm Login — Email OTP")
        self.setModal(True)
        self.setMinimumSize(500, 400)
        self._build_ui(reason_text)

        if auto_send_otp and self.client.email:
            self.email_input.setText(self.client.email)
            QTimer.singleShot(50, self._send_otp)

    def _build_ui(self, reason_text: str) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 22)
        root.setSpacing(14)

        title_row = QHBoxLayout()
        title_row.setSpacing(10)
        self.dialog_radar = RadarWidget(size=28)
        self.dialog_radar.set_mode("offline")
        title_row.addWidget(self.dialog_radar)

        title = QLabel("Sign In to playmetalstorm.com")
        title.setStyleSheet("font-size: 18px; font-weight: 700; color: #f8fafc;")
        title_row.addWidget(title)
        title_row.addStretch()
        root.addLayout(title_row)

        subtitle = QLabel(
            reason_text
            or "Enter your Metalstorm Starform ID email. A one-time verification code (OTP) will be sent to your inbox."
        )
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet("color: #94a3b8; font-size: 12.5px;")
        root.addWidget(subtitle)

        self.stack = QStackedWidget()
        self.stack_opacity = QGraphicsOpacityEffect(self.stack)
        self.stack_opacity.setOpacity(1.0)
        self.stack.setGraphicsEffect(self.stack_opacity)
        root.addWidget(self.stack, stretch=1)

        # --- Step 1: Email Page ---
        email_page = QWidget()
        ep_layout = QVBoxLayout(email_page)
        ep_layout.setContentsMargins(0, 6, 0, 0)
        ep_layout.setSpacing(12)

        ep_label = QLabel("Email Address")
        ep_label.setStyleSheet("font-weight: 600; color: #cbd5e1;")
        ep_layout.addWidget(ep_label)

        self.email_input = QLineEdit(self.client.email)
        self.email_input.setPlaceholderText("pilot@example.com")
        self.email_input.setMinimumHeight(42)
        self.email_input.returnPressed.connect(self._send_otp)
        ep_layout.addWidget(self.email_input)

        ep_layout.addStretch()

        ep_btn_row = QHBoxLayout()
        ep_btn_row.addStretch()
        self.cancel_btn_1 = QPushButton("Cancel")
        self.cancel_btn_1.setAutoDefault(False)
        self.cancel_btn_1.setDefault(False)
        self.cancel_btn_1.clicked.connect(self.reject)
        ep_btn_row.addWidget(self.cancel_btn_1)

        self.send_otp_btn = QPushButton("Send OTP Code")
        self.send_otp_btn.setObjectName("PrimaryButton")
        self.send_otp_btn.setAutoDefault(False)
        self.send_otp_btn.setDefault(False)
        self.send_otp_btn.clicked.connect(self._send_otp)
        ep_btn_row.addWidget(self.send_otp_btn)
        ep_layout.addLayout(ep_btn_row)

        self.stack.addWidget(email_page)

        # --- Step 2: OTP Entry Page ---
        otp_page = QWidget()
        op_layout = QVBoxLayout(otp_page)
        op_layout.setContentsMargins(0, 6, 0, 0)
        op_layout.setSpacing(12)

        self.otp_sent_label = QLabel("")
        self.otp_sent_label.setWordWrap(True)
        self.otp_sent_label.setStyleSheet("color: #38bdf8; font-weight: 600;")
        op_layout.addWidget(self.otp_sent_label)

        otp_label = QLabel("Enter OTP Code from Email")
        otp_label.setStyleSheet("font-weight: 600; color: #cbd5e1;")
        op_layout.addWidget(otp_label)

        self.otp_input = QLineEdit()
        self.otp_input.setPlaceholderText("Enter code")
        self.otp_input.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.otp_input.setFixedHeight(58)
        self.otp_input.setStyleSheet(
            "font-size: 22px; font-weight: 700; letter-spacing: 6px; padding: 6px 14px;"
        )
        self.otp_input.returnPressed.connect(self._verify_otp)
        op_layout.addWidget(self.otp_input)

        op_layout.addSpacing(8)

        op_btn_row = QHBoxLayout()
        self.change_email_btn = QPushButton("Change Email")
        self.change_email_btn.setAutoDefault(False)
        self.change_email_btn.setDefault(False)
        self.change_email_btn.clicked.connect(self._go_to_email_step)
        op_btn_row.addWidget(self.change_email_btn)

        self.resend_btn = QPushButton("Resend OTP")
        self.resend_btn.setAutoDefault(False)
        self.resend_btn.setDefault(False)
        self.resend_btn.clicked.connect(self._send_otp)
        op_btn_row.addWidget(self.resend_btn)

        op_btn_row.addStretch()

        self.verify_btn = QPushButton("Verify && Login")
        self.verify_btn.setObjectName("PrimaryButton")
        self.verify_btn.setAutoDefault(False)
        self.verify_btn.setDefault(False)
        self.verify_btn.clicked.connect(self._verify_otp)
        op_btn_row.addWidget(self.verify_btn)
        op_layout.addLayout(op_btn_row)

        self.stack.addWidget(otp_page)

        self.feedback_label = QLabel("")
        self.feedback_label.setWordWrap(True)
        self.feedback_label.setStyleSheet("color: #94a3b8; font-size: 12px;")
        root.addWidget(self.feedback_label)

    def _animate_stack_to(self, index: int) -> None:
        self.stack.setCurrentIndex(index)
        self.adjustSize()
        anim = QPropertyAnimation(self.stack_opacity, b"opacity", self)
        anim.setDuration(240)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.start()
        self._fade_anim = anim

    def _set_busy(self, busy: bool, message: str = "", is_error: bool = False) -> None:
        self.dialog_radar.set_mode("syncing" if busy else "offline")
        self.send_otp_btn.setEnabled(not busy)
        self.verify_btn.setEnabled(not busy)
        self.resend_btn.setEnabled(not busy)
        self.change_email_btn.setEnabled(not busy)
        self.email_input.setEnabled(not busy)
        self.otp_input.setEnabled(not busy)

        color = "#f87171" if is_error else "#94a3b8"
        self.feedback_label.setStyleSheet(f"color: {color}; font-size: 12px;")
        self.feedback_label.setText(message)

    def _go_to_email_step(self) -> None:
        self._animate_stack_to(0)
        self.feedback_label.setText("")
        self.email_input.setFocus()

    def _send_otp(self) -> None:
        email = self.email_input.text().strip().lower()
        if not email or "@" not in email:
            self._set_busy(False, "Please enter a valid email address.", is_error=True)
            return

        self._set_busy(True, f"Sending OTP code to {email}...")
        self._worker = ApiWorker(lambda: self.client.request_otp(email), self)
        self._worker.finished_ok.connect(lambda _: self._on_otp_sent(email))
        self._worker.failed.connect(self._on_otp_send_failed)
        self._worker.start()

    def _on_otp_sent(self, email: str) -> None:
        self.otp_sent_label.setText(
            f"OTP sent to {email}. Check your inbox (and spam folder) and enter the code below."
        )
        self._animate_stack_to(1)
        self.otp_input.clear()
        self._set_busy(False, "Waiting for OTP code...")
        self.otp_input.setFocus()

    def _on_otp_send_failed(self, exc: Exception) -> None:
        self._set_busy(False, str(exc), is_error=True)

    def _verify_otp(self) -> None:
        email = self.email_input.text().strip().lower()
        pin = self.otp_input.text().strip()
        if not pin:
            self._set_busy(False, "Please enter the OTP code from your email.", is_error=True)
            return

        self._set_busy(True, "Verifying OTP code...")
        self._worker = ApiWorker(lambda: self.client.verify_otp(email, pin), self)
        self._worker.finished_ok.connect(self._on_verified)
        self._worker.failed.connect(self._on_verify_failed)
        self._worker.start()

    def _on_verified(self, _: Any) -> None:
        self.dialog_radar.set_mode("active")
        self._set_busy(False, "Login successful!")
        self.accept()

    def _on_verify_failed(self, exc: Exception) -> None:
        self._set_busy(False, str(exc), is_error=True)
        self.otp_input.selectAll()
        self.otp_input.setFocus()
