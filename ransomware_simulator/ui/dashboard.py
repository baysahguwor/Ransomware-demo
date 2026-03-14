from __future__ import annotations

from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from simulator import RansomwareSimulator
from system_info import collect_system_info
from ui.computer_graphics import ComputerGraphicsWidget
from ui.controls import ControlBar
from ui.ransom_screen import RansomScreen
from ui.victim_explorer import VictimExplorerWidget


class Bridge(QObject):
    status = Signal(str)
    feed = Signal(str)
    progress = Signal(int, int)
    event = Signal(str, str)
    complete = Signal(dict)


class DashboardWindow(QMainWindow):
    def __init__(self, base_dir: Path) -> None:
        super().__init__()
        self.base_dir = base_dir
        self.simulator = RansomwareSimulator(base_dir)
        self.bridge = Bridge()
        self.ransom_screen = RansomScreen(self._handle_pay_ransom, self._attempt_key_decrypt)

        self._paused = False
        self._deadline: datetime | None = None
        self._payment_key: str | None = None
        self._key_verified = False

        self.setWindowTitle("Ransomware Attack Simulator - Safe Demo")
        self.resize(1450, 900)

        self._build_ui()
        self._connect_signals()
        self._wire_buttons()

        self._refresh_system_info()
        self._load_initial_files()

        self.system_timer = QTimer(self)
        self.system_timer.timeout.connect(self._refresh_system_info)
        self.system_timer.start(2000)

        self.countdown_timer = QTimer(self)
        self.countdown_timer.timeout.connect(self._update_countdown)
        self.countdown_timer.start(1000)

        self.explorer_timer = QTimer(self)
        self.explorer_timer.timeout.connect(self._refresh_explorer)
        self.explorer_timer.start(350)

    def _build_ui(self) -> None:
        root = QWidget(self)
        self.setCentralWidget(root)

        main_layout = QVBoxLayout(root)
        main_layout.setSpacing(12)
        main_layout.setContentsMargins(14, 14, 14, 14)

        title = QLabel("Ransomware Attack Simulation Console")
        title.setFont(QFont("Consolas", 22, QFont.Weight.Bold))
        title.setStyleSheet("color: #ff4b4b;")

        subtitle = QLabel("Controlled, reversible, education-only behavior simulation")
        subtitle.setStyleSheet("color: #9ccfd8; font-size: 14px;")

        top = QVBoxLayout()
        top.addWidget(title)
        top.addWidget(subtitle)

        panel_layout = QGridLayout()
        panel_layout.setHorizontalSpacing(12)
        panel_layout.setVerticalSpacing(12)

        self.status_panel = self._panel("Attack Status")
        self.feed_panel = self._panel("File Encryption Feed")
        self.system_panel = self._panel("Victim System Info")
        self.graphics_panel = self._panel("Computer Propagation Graphics")
        self.explorer_panel = self._panel("Victim File Explorer")
        self.timeline_panel = self._panel("Attack Timeline Logs")

        panel_layout.addWidget(self.status_panel, 0, 0)
        panel_layout.addWidget(self.system_panel, 0, 1)
        panel_layout.addWidget(self.graphics_panel, 0, 2)
        panel_layout.addWidget(self.explorer_panel, 1, 0, 1, 3)
        panel_layout.addWidget(self.feed_panel, 2, 0, 1, 2)
        panel_layout.addWidget(self.timeline_panel, 2, 2)
        panel_layout.setColumnStretch(0, 2)
        panel_layout.setColumnStretch(1, 2)
        panel_layout.setColumnStretch(2, 2)
        panel_layout.setRowStretch(1, 3)
        panel_layout.setRowStretch(2, 2)

        self.controls = ControlBar()

        main_layout.addLayout(top)
        main_layout.addLayout(panel_layout)
        main_layout.addLayout(self.controls)

        self._build_status_panel()
        self._build_feed_panel()
        self._build_system_panel()
        self._build_graphics_panel()
        self._build_explorer_panel()
        self._build_timeline_panel()

        self.setStyleSheet(
            """
            QWidget {
                background-color: #0b1220;
                color: #dce6f2;
                font-family: 'Consolas';
            }
            QFrame {
                background-color: #111a2b;
                border: 1px solid #22324f;
                border-radius: 8px;
            }
            QLabel#panelTitle {
                color: #7fd5ff;
                font-size: 15px;
                font-weight: bold;
            }
            QProgressBar {
                border: 1px solid #2c4e66;
                border-radius: 4px;
                background: #0f1727;
                text-align: center;
                color: #dce6f2;
            }
            QProgressBar::chunk {
                background-color: #ff3b3b;
            }
            QTextEdit {
                background-color: #0d1424;
                border: 1px solid #1e2f4a;
            }
            QPushButton {
                background-color: #17243a;
                border: 1px solid #2d466f;
                color: #dce6f2;
                border-radius: 6px;
                padding: 6px 10px;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #203453;
            }
            """
        )

    def _panel(self, title: str) -> QFrame:
        frame = QFrame()
        layout = QVBoxLayout(frame)
        header = QLabel(title)
        header.setObjectName("panelTitle")
        layout.addWidget(header)
        return frame

    def _build_status_panel(self) -> None:
        layout = self.status_panel.layout()

        self.status_label = QLabel("Status: Idle")
        self.files_found_label = QLabel("Files Found: 0")
        self.files_encrypted_label = QLabel("Files Encrypted: 0")
        self.countdown_label = QLabel("Countdown: 72:00:00")
        self.payment_label = QLabel("Payment: Pending")

        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)

        for w in [
            self.status_label,
            self.files_found_label,
            self.files_encrypted_label,
            self.countdown_label,
            self.payment_label,
            self.progress_bar,
        ]:
            layout.addWidget(w)

    def _build_feed_panel(self) -> None:
        layout = self.feed_panel.layout()
        self.feed_text = QTextEdit()
        self.feed_text.setReadOnly(True)
        layout.addWidget(self.feed_text)

    def _build_system_panel(self) -> None:
        layout = self.system_panel.layout()

        self.computer_label = QLabel("Computer: -")
        self.os_label = QLabel("OS: -")
        self.user_label = QLabel("Username: -")
        self.cpu_label = QLabel("CPU: -")
        self.memory_label = QLabel("Memory: -")

        for w in [
            self.computer_label,
            self.os_label,
            self.user_label,
            self.cpu_label,
            self.memory_label,
        ]:
            layout.addWidget(w)

    def _build_graphics_panel(self) -> None:
        layout = self.graphics_panel.layout()
        self.graphics_widget = ComputerGraphicsWidget()
        self.graphics_hint = QLabel("Animated view of simulated lateral movement and file-lock propagation")
        self.graphics_hint.setStyleSheet("color: #8fb7d4; font-size: 12px;")
        layout.addWidget(self.graphics_widget)
        layout.addWidget(self.graphics_hint)

    def _build_timeline_panel(self) -> None:
        layout = self.timeline_panel.layout()
        self.timeline_text = QTextEdit()
        self.timeline_text.setReadOnly(True)
        layout.addWidget(self.timeline_text)

    def _build_explorer_panel(self) -> None:
        layout = self.explorer_panel.layout()
        self.explorer_widget = VictimExplorerWidget(self.simulator.demo_dir)
        self.explorer_widget.setMinimumHeight(360)
        layout.addWidget(self.explorer_widget)

    def _connect_signals(self) -> None:
        self.bridge.status.connect(self._set_status)
        self.bridge.feed.connect(self._append_feed)
        self.bridge.progress.connect(self._update_progress)
        self.bridge.event.connect(self._append_event)
        self.bridge.complete.connect(self._on_attack_complete)

    def _wire_buttons(self) -> None:
        self.controls.start_btn.clicked.connect(self._start_attack)
        self.controls.pause_btn.clicked.connect(self._toggle_pause)
        self.controls.reset_btn.clicked.connect(self._reset_demo)
        self.controls.decrypt_btn.clicked.connect(self._request_and_decrypt_with_key)
        self.controls.generate_btn.clicked.connect(self._generate_files)

    def _load_initial_files(self) -> None:
        created = self.simulator.generate_new_victim_files()
        self._refresh_explorer()
        self._append_feed(f"Generated {created} victim files")
        self._append_event("VICTIM_FILES_GENERATED", f"Generated {created} files")

    def _start_attack(self) -> None:
        started = self.simulator.start_attack(
            on_status=self.bridge.status.emit,
            on_feed=self.bridge.feed.emit,
            on_progress=self.bridge.progress.emit,
            on_event=self.bridge.event.emit,
            on_complete=self.bridge.complete.emit,
        )
        if not started:
            QMessageBox.information(self, "Simulation", "Attack simulation is already running.")
            return
        self._payment_key = None
        self._key_verified = False
        self.ransom_screen.set_generated_key(None)
        self.ransom_screen.set_status_message("Awaiting payment and decryption key submission.")
        self._set_status("Start ransomware attack simulation")
        self.graphics_widget.set_attack_active(True)
        self.graphics_widget.set_paused(False)
        self.graphics_widget.set_progress(0.0)
        self._paused = False
        self.controls.pause_btn.setText("Pause Simulation")

    def _toggle_pause(self) -> None:
        if not self.simulator.is_running():
            return

        if self._paused:
            self.simulator.resume()
            self._paused = False
            self.graphics_widget.set_paused(False)
            self.controls.pause_btn.setText("Pause Simulation")
            self._set_status("Simulation resumed")
            self._append_event("ATTACK_RESUMED", "Simulation resumed")
            return

        self.simulator.pause()
        self._paused = True
        self.graphics_widget.set_paused(True)
        self.controls.pause_btn.setText("Resume Simulation")
        self._set_status("Simulation paused")
        self._append_event("ATTACK_PAUSED", "Simulation paused")

    def _reset_demo(self) -> None:
        count = self.simulator.reset_demo()
        self.progress_bar.setValue(0)
        self.files_found_label.setText(f"Files Found: {count}")
        self.files_encrypted_label.setText("Files Encrypted: 0")
        self._set_status("Demo reset complete")
        self.feed_text.clear()
        self.timeline_text.clear()
        self.graphics_widget.reset()
        self._payment_key = None
        self._key_verified = False
        self.ransom_screen.set_generated_key(None)
        self.ransom_screen.set_status_message("Awaiting payment and decryption key submission.")
        self._refresh_explorer()
        self._append_feed(f"Demo reset and regenerated {count} files")
        self._append_event("DEMO_RESET", f"Regenerated {count} files")

    def _generate_files(self) -> None:
        count = self.simulator.generate_new_victim_files()
        self._set_status("New victim files generated")
        self.files_found_label.setText(f"Files Found: {count}")
        self.files_encrypted_label.setText("Files Encrypted: 0")
        self.progress_bar.setValue(0)
        self.graphics_widget.reset()
        self._payment_key = None
        self._key_verified = False
        self.ransom_screen.set_generated_key(None)
        self.ransom_screen.set_status_message("Awaiting payment and decryption key submission.")
        self._refresh_explorer()
        self._append_feed(f"Generated {count} new victim files")
        self._append_event("VICTIM_FILES_GENERATED", f"Generated {count} files")

    def _decrypt_files(self) -> None:
        restored = self.simulator.decrypt_all(
            on_status=self.bridge.status.emit,
            on_feed=self.bridge.feed.emit,
            on_progress=self.bridge.progress.emit,
            on_event=self.bridge.event.emit,
        )
        self._append_feed(f"Recovery complete. Restored {restored} files")
        self.payment_label.setText("Payment: Not required in demo")
        self.graphics_widget.reset()
        self._refresh_explorer()
        if self.ransom_screen.isVisible():
            self.ransom_screen.hide()

    def _request_and_decrypt_with_key(self) -> None:
        if self._key_verified:
            self._decrypt_files()
            return

        key_text, ok = QInputDialog.getText(self, "Decryption Key", "Enter decryption key:")
        if not ok:
            return
        self._attempt_key_decrypt(key_text.strip())

    def _handle_pay_ransom(self) -> None:
        self._payment_key = self.simulator.engine.generate_fake_key()
        self.ransom_screen.set_generated_key(self._payment_key)
        self.ransom_screen.set_status_message("Payment confirmed (simulated). Key generated.")
        self.payment_label.setText("Payment: Confirmed (simulated)")
        self._append_feed("Payment simulator: fake transaction confirmed")
        self._append_feed(f"Generated victim decryption key: {self._payment_key}")
        self._append_event("PAYMENT_CONFIRMED", "Simulated ransom payment accepted")
        self._append_event("DECRYPTION_KEY_ISSUED", "Generated decryption key for victim")

    def _attempt_key_decrypt(self, key_text: str) -> None:
        if not self._payment_key:
            self.ransom_screen.set_status_message("No key exists yet. Click 'Pay Ransome & get decryption key'.", is_error=True)
            QMessageBox.warning(self, "Missing Key", "No decryption key generated yet. Use the payment button first.")
            return

        if key_text != self._payment_key:
            self.ransom_screen.set_status_message("Invalid key. Access denied.", is_error=True)
            self._append_event("INVALID_KEY", "Incorrect decryption key submitted")
            QMessageBox.critical(self, "Invalid Key", "The decryption key is incorrect.")
            return

        self._key_verified = True
        self.ransom_screen.set_status_message("Key accepted. Starting simulated decryption.")
        self._append_event("KEY_ACCEPTED", "Valid decryption key submitted")
        self._decrypt_files()

    def _set_status(self, message: str) -> None:
        self.status_label.setText(f"Status: {message}")

    def _append_feed(self, message: str) -> None:
        stamp = datetime.now().strftime("%H:%M:%S")
        self.feed_text.append(f"[{stamp}] {message}")

    def _append_event(self, event_type: str, description: str) -> None:
        stamp = datetime.now().strftime("%H:%M:%S")
        self.timeline_text.append(f"[{stamp}] {event_type}: {description}")

    def _update_progress(self, encrypted: int, total: int) -> None:
        safe_total = max(1, total)
        percent = int((encrypted / safe_total) * 100)
        self.progress_bar.setValue(percent)
        self.graphics_widget.set_progress(percent / 100)
        self.files_found_label.setText(f"Files Found: {total}")
        self.files_encrypted_label.setText(f"Files Encrypted: {encrypted}")
        self._refresh_explorer()

    def _on_attack_complete(self, summary: dict) -> None:
        self._deadline = None
        deadline_text = summary.get("deadline")
        if deadline_text:
            self._deadline = datetime.fromisoformat(deadline_text)
            self.ransom_screen.set_deadline(self._deadline)

        self._set_status("Attack finished. Ransom note deployed")
        self.payment_label.setText("Payment: Awaiting fake Bitcoin transfer")
        self._payment_key = None
        self._key_verified = False
        self.ransom_screen.set_generated_key(None)
        self.ransom_screen.set_status_message("Awaiting payment and decryption key submission.")
        self.graphics_widget.set_attack_active(False)
        self.graphics_widget.set_paused(False)
        self.graphics_widget.set_progress(1.0)
        self._append_feed("Ransom note dropped: READ_ME_NOW.txt")
        self._append_event("ATTACK_FINISHED", "Encryption routine completed")
        self._refresh_explorer()

        self.ransom_screen.showFullScreen()

    def _refresh_system_info(self) -> None:
        info = collect_system_info()
        self.computer_label.setText(f"Computer: {info['computer_name']}")
        self.os_label.setText(f"OS: {info['os']}")
        self.user_label.setText(f"Username: {info['username']}")
        self.cpu_label.setText(f"CPU Usage: {info['cpu']}")
        self.memory_label.setText(f"Memory Usage: {info['memory']}")

    def _update_countdown(self) -> None:
        if self._deadline is None:
            return

        remaining = self._deadline - datetime.now()
        total_seconds = max(0, int(remaining.total_seconds()))
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        seconds = total_seconds % 60
        self.countdown_label.setText(f"Countdown: {hours:02}:{minutes:02}:{seconds:02}")

    def _refresh_explorer(self) -> None:
        self.explorer_widget.refresh()
