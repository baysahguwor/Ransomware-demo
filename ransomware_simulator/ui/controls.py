from __future__ import annotations

from PySide6.QtWidgets import QHBoxLayout, QPushButton


class ControlBar(QHBoxLayout):
    def __init__(self) -> None:
        super().__init__()
        self.setSpacing(10)

        self.start_btn = QPushButton("Start Attack")
        self.pause_btn = QPushButton("Pause Simulation")
        self.reset_btn = QPushButton("Reset Demo")
        self.decrypt_btn = QPushButton("Decrypt Files")
        self.generate_btn = QPushButton("Generate New Victim Files")

        for btn in [
            self.start_btn,
            self.pause_btn,
            self.reset_btn,
            self.decrypt_btn,
            self.generate_btn,
        ]:
            btn.setMinimumHeight(38)
            self.addWidget(btn)
