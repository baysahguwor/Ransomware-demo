from __future__ import annotations

from math import sin

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import QWidget


class ComputerGraphicsWidget(QWidget):
    """Animated network-computer scene for attack propagation visualization."""

    def __init__(self) -> None:
        super().__init__()
        self.setMinimumHeight(230)

        self._attack_active = False
        self._paused = False
        self._progress = 0.0
        self._phase = 0.0

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(33)

    def set_attack_active(self, active: bool) -> None:
        self._attack_active = active
        self.update()

    def set_paused(self, paused: bool) -> None:
        self._paused = paused
        self.update()

    def set_progress(self, progress: float) -> None:
        self._progress = max(0.0, min(1.0, progress))
        self.update()

    def reset(self) -> None:
        self._attack_active = False
        self._paused = False
        self._progress = 0.0
        self.update()

    def _tick(self) -> None:
        if self._attack_active and not self._paused:
            self._phase += 0.06
        else:
            self._phase += 0.02
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = self.rect().adjusted(8, 8, -8, -8)

        bg = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        bg.setColorAt(0.0, QColor("#0e1a2f"))
        bg.setColorAt(1.0, QColor("#09111f"))
        painter.setPen(QPen(QColor("#233554"), 1.5))
        painter.setBrush(bg)
        painter.drawRoundedRect(rect, 10, 10)

        attacker = QPointF(rect.left() + rect.width() * 0.18, rect.center().y())
        victims = [
            QPointF(rect.left() + rect.width() * 0.58, rect.top() + rect.height() * 0.25),
            QPointF(rect.left() + rect.width() * 0.82, rect.top() + rect.height() * 0.26),
            QPointF(rect.left() + rect.width() * 0.58, rect.top() + rect.height() * 0.72),
            QPointF(rect.left() + rect.width() * 0.82, rect.top() + rect.height() * 0.73),
        ]

        infected_nodes = int(round(self._progress * len(victims)))

        for idx, victim in enumerate(victims):
            self._draw_link(painter, attacker, victim)
            infected = idx < infected_nodes
            self._draw_computer(painter, victim, infected=infected)

        self._draw_computer(painter, attacker, infected=self._attack_active)

        painter.setPen(QColor("#9fd3ff"))
        painter.setFont(QFont("Consolas", 10))
        status = "Propagation paused" if self._paused else "Propagation active" if self._attack_active else "Standby"
        painter.drawText(rect.adjusted(12, 8, -12, -8), Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft, status)

    def _draw_link(self, painter: QPainter, src: QPointF, dst: QPointF) -> None:
        line_color = QColor("#2f4f7a")
        if self._attack_active:
            wave = int(40 + 90 * (0.5 + 0.5 * sin(self._phase * 3.0)))
            line_color = QColor(255, 70, 70, wave + 80)

        painter.setPen(QPen(line_color, 2))
        painter.drawLine(src, dst)

        if self._attack_active and not self._paused:
            # Moving packet dot to imply spread across the network links.
            t = (sin(self._phase * 2.8) + 1.0) / 2.0
            x = src.x() + (dst.x() - src.x()) * t
            y = src.y() + (dst.y() - src.y()) * t
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#ff6464"))
            painter.drawEllipse(QPointF(x, y), 4, 4)

    def _draw_computer(self, painter: QPainter, center: QPointF, infected: bool) -> None:
        width = 48
        height = 32

        screen = QRectF(center.x() - width / 2, center.y() - height / 2, width, height)
        stand = QRectF(center.x() - 4, center.y() + height / 2, 8, 10)
        base = QRectF(center.x() - 16, center.y() + height / 2 + 8, 32, 5)

        border_color = QColor("#7ec8ff")
        fill_color = QColor("#123250")

        if infected:
            pulse = int(150 + 80 * (0.5 + 0.5 * sin(self._phase * 4.0)))
            border_color = QColor(255, 90, 90)
            fill_color = QColor(pulse, 28, 34)

        painter.setPen(QPen(border_color, 1.8))
        painter.setBrush(fill_color)
        painter.drawRoundedRect(screen, 4, 4)

        painter.setBrush(QColor("#8aa8c4"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRect(stand)
        painter.drawRoundedRect(base, 2, 2)

        if infected:
            self._draw_lock_icon(painter, QPointF(center.x() + 18, center.y() - 18))

    def _draw_lock_icon(self, painter: QPainter, pos: QPointF) -> None:
        body = QRectF(pos.x() - 6, pos.y() - 2, 12, 9)
        shackle = QRectF(pos.x() - 4, pos.y() - 8, 8, 8)

        painter.setPen(QPen(QColor("#ffce52"), 1.5))
        painter.setBrush(QColor("#9b6e00"))
        painter.drawArc(shackle, 0, 180 * 16)
        painter.drawRoundedRect(body, 2, 2)
