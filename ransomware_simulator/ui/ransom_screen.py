from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QColor, QFont, QPalette
from PySide6.QtWidgets import QFrame, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget


class RansomScreen(QWidget):
    def __init__(self, on_pay_click, on_submit_key) -> None:
        super().__init__()
        self._deadline: datetime | None = None
        self._blink_on = True

        self.setWindowTitle("Windows Security")

        palette = self.palette()
        palette.setColor(QPalette.ColorRole.Window, QColor("#1f2836"))
        self.setPalette(palette)
        self.setAutoFillBackground(True)

        layout = QVBoxLayout(self)
        layout.setSpacing(0)
        layout.setContentsMargins(0, 0, 0, 0)

        shell = QFrame()
        shell_layout = QVBoxLayout(shell)
        shell_layout.setSpacing(0)
        shell_layout.setContentsMargins(0, 0, 0, 0)

        title_bar = QLabel("Windows Security - Threat Protection")
        title_bar.setMinimumHeight(42)
        title_bar.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        title_bar.setStyleSheet(
            "background: #0078d7; color: white; font-family: 'Segoe UI'; font-size: 14px; padding-left: 14px;"
        )

        panel = QFrame()
        panel.setStyleSheet(
            "QFrame {background: #f5f7fa; border: 1px solid #c7d0dc;}"
            "QLabel {font-family: 'Segoe UI'; color: #1a1a1a;}"
        )
        panel_layout = QVBoxLayout(panel)
        panel_layout.setSpacing(12)
        panel_layout.setContentsMargins(36, 24, 36, 24)

        self.warning = QLabel("Critical Alert: Your Files Are Encrypted")
        self.warning.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.warning.setFont(QFont("Segoe UI", 20, QFont.Weight.Bold))
        self.warning.setStyleSheet("color: #b00020;")

        self.message = QLabel(
            "All your important files have been encrypted.\n"
            "To regain access, payment and a valid decryption key are required.\n"
            "This is a controlled cybersecurity demo environment."
        )
        self.message.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.message.setStyleSheet("font-size: 15px;")

        self.wallet = QLabel("Bitcoin Wallet: 1ABCDXYZFakeBitcoinAddress")
        self.wallet.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.wallet.setStyleSheet("color: #8a5a00; font-size: 15px; font-family: Consolas;")

        self.timer_label = QLabel("Time Remaining: 72:00:00")
        self.timer_label.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.timer_label.setStyleSheet("color: #b00020; font-size: 24px; font-family: Consolas;")

        self.generated_key_label = QLabel("Decryption Key: (not generated)")
        self.generated_key_label.setStyleSheet("font-size: 14px; color: #003f7f; font-family: Consolas;")

        self.key_input = QLineEdit()
        self.key_input.setPlaceholderText("Paste decryption key and click Submit Key and Decrypt")
        self.key_input.setMinimumHeight(34)
        self.key_input.setStyleSheet("padding: 6px; font-family: Consolas; font-size: 13px;")

        self.pay_btn = QPushButton("Pay Ransome & get decryption key")
        self.pay_btn.setMinimumHeight(44)
        self.pay_btn.setStyleSheet(
            "QPushButton {background: #0078d7; color: white; border: 0; font-family: 'Segoe UI'; font-size: 15px;}"
            "QPushButton:hover {background: #0063b1;}"
        )
        self.pay_btn.clicked.connect(on_pay_click)

        self.submit_btn = QPushButton("Submit Key and Decrypt")
        self.submit_btn.setMinimumHeight(44)
        self.submit_btn.setStyleSheet(
            "QPushButton {background: #107c10; color: white; border: 0; font-family: 'Segoe UI'; font-size: 15px;}"
            "QPushButton:hover {background: #0b610b;}"
        )
        self.submit_btn.clicked.connect(lambda: on_submit_key(self.key_input.text().strip()))

        self.status_label = QLabel("Awaiting payment and decryption key submission.")
        self.status_label.setStyleSheet("font-size: 13px; color: #334155;")

        panel_layout.addWidget(self.warning)
        panel_layout.addWidget(self.message)
        panel_layout.addWidget(self.wallet)
        panel_layout.addWidget(self.timer_label)
        panel_layout.addWidget(self.generated_key_label)
        panel_layout.addWidget(self.key_input)
        panel_layout.addWidget(self.pay_btn)
        panel_layout.addWidget(self.submit_btn)
        panel_layout.addWidget(self.status_label)

        shell_layout.addWidget(title_bar)
        shell_layout.addWidget(panel)

        layout.addStretch(1)
        layout.addWidget(shell, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addStretch(1)

        shell.setFixedWidth(780)

        self.blink_timer = QTimer(self)
        self.blink_timer.timeout.connect(self._blink_warning)
        self.blink_timer.start(500)

        self.countdown_timer = QTimer(self)
        self.countdown_timer.timeout.connect(self._update_countdown)
        self.countdown_timer.start(1000)

    def set_deadline(self, deadline: datetime | None) -> None:
        self._deadline = deadline

    def set_generated_key(self, key: str | None) -> None:
        if key:
            self.generated_key_label.setText(f"Decryption Key: {key}")
            self.key_input.setText(key)
        else:
            self.generated_key_label.setText("Decryption Key: (not generated)")
            self.key_input.clear()

    def set_status_message(self, message: str, is_error: bool = False) -> None:
        color = "#b00020" if is_error else "#334155"
        self.status_label.setStyleSheet(f"font-size: 13px; color: {color};")
        self.status_label.setText(message)

    def _blink_warning(self) -> None:
        self._blink_on = not self._blink_on
        self.warning.setStyleSheet("color: #b00020;" if self._blink_on else "color: #62000f;")

    def _update_countdown(self) -> None:
        if self._deadline is None:
            return
        remaining = self._deadline - datetime.now()
        total_seconds = max(0, int(remaining.total_seconds()))

        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        seconds = total_seconds % 60

        self.timer_label.setText(f"Time Remaining: {hours:02}:{minutes:02}:{seconds:02}")
