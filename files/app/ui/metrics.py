"""Карточки и диаграммы по уже загруженным данным отчётов."""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import (
    QFrame, QLabel, QVBoxLayout, QWidget,
)

from app.ui.motion import Tween, enabled
from app.ui.theme import (
    ACCENT, GLOW, LINE, PANEL, TEXT, TEXT_MUTED,
)


class MetricValue(QLabel):
    """Мягкая смена числа, только пока карточка видна."""

    def __init__(self):
        super().__init__("—")
        self.target = "—"
        self.change = Tween(self, 310, self._frame)

    def setText(self, text):
        if text == self.target:
            return
        self.change.stop()
        self.target = text
        unit = " ₽" if text.endswith(" ₽") else ""
        old = self.text().removesuffix(unit).replace(" ", "")
        new = text.removesuffix(unit).replace(" ", "")
        if (enabled() and self.isVisible() and old.isdecimal()
                and new.isdecimal() and not self.hasSelectedText()):
            self.unit = unit
            self.change.play(int(old), int(new))
        else:
            super().setText(text)

    def _frame(self, value):
        if value == self.change.endValue():
            super().setText(self.target)
        else:
            number = f"{round(value):,}".replace(",", " ")
            super().setText(number + self.unit)

    def hideEvent(self, event):
        self.change.stop()
        super().setText(self.target)
        super().hideEvent(event)


def metric(label, *, small=False):
    card = QFrame()
    card.setObjectName("metric")
    layout = QVBoxLayout(card)
    layout.setContentsMargins(15, 10, 15, 11)
    layout.setSpacing(3)
    title = QLabel(label)
    title.setProperty("muted", True)
    title.setWordWrap(True)
    value = MetricValue()
    value.setObjectName("metricSmall" if small else "metricValue")
    layout.addWidget(title)
    layout.addWidget(value)
    return card, value


class Chart(QWidget):
    def __init__(self):
        super().__init__()
        self.progress = 1.
        self.animation = Tween(self, 460, self._frame)

    def _frame(self, value):
        self.progress = value
        self.update()

    def replay(self):
        if self.isVisible():
            self.animation.play()
        self.update()

    def showEvent(self, event):
        super().showEvent(event)
        self.replay()

    def hideEvent(self, event):
        self.animation.stop()
        self.progress = 1.
        super().hideEvent(event)

    def panel(self, painter):
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QColor(PANEL))
        painter.setPen(QColor(LINE))
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(.5, .5, -.5, -.5),
                                10, 10)


class ShareChart(Chart):
    """Доля от общего числа. Пустая выборка отличается от нулевой доли."""

    def __init__(self, label, large=False):
        super().__init__()
        self.title = label
        self.large = large
        self.share = None
        self.setMinimumHeight(132 if large else 72)

    def set_values(self, part, total):
        self.share = float(part / total) if total else None
        self.setAccessibleName(f"{self.title} — {self.value_text()}")
        self.setToolTip(self.accessibleName())
        self.replay()

    def value_text(self):
        return f"{self.share:.0%}" if self.share is not None else "Нет данных"

    def paintEvent(self, event):
        with QPainter(self) as p:
            self.panel(p)
            side = min(80 if self.large else 44, self.height() - 22)
            rect = QRectF(22 if self.large else 16,
                          (self.height() - side) / 2, side, side)
            pen = QPen(QColor(LINE), 8 if self.large else 5)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(rect)
            if self.share:
                gradient = QLinearGradient(rect.topLeft(), rect.bottomRight())
                gradient.setColorAt(0, QColor(TEXT))
                gradient.setColorAt(1, QColor(GLOW))
                pen.setBrush(gradient)
                p.setPen(pen)
                span = round(5760 * self.share * self.progress)
                p.drawArc(rect, 90 * 16, -span)

            left = rect.right() + (26 if self.large else 16)
            width = self.width() - left - 8
            center = self.height() / 2
            p.setPen(QColor(TEXT_MUTED))
            flags = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
            p.drawText(QRectF(left, center - 28, width, 30),
                       flags | Qt.TextFlag.TextWordWrap, self.title)
            font = self.font()
            font.setPixelSize(26 if self.large else 20)
            font.setBold(True)
            p.setFont(font)
            p.setPen(QColor(TEXT))
            p.drawText(QRectF(left, center - 3, width, 32),
                       flags, self.value_text())


class MonthlyChart(Chart):
    def __init__(self, personal=False):
        super().__init__()
        self.personal = personal
        self.rows = []
        self.hovered = -1
        self.setMouseTracking(True)
        self.setMinimumHeight(116)

    def set_rows(self, rows):
        self.rows = list(rows)
        self.setAccessibleName("Посещения по месяцам")
        self.setAccessibleDescription("; ".join(
            f"{m} — {n}" for m, n, _ in self.rows
        ))
        self.replay()

    def mouseMoveEvent(self, event):
        step = (self.width() - 28) / max(1, len(self.rows))
        index = int((event.position().x() - 14) // step)
        if index != self.hovered:
            self.hovered = index
            if 0 <= index < len(self.rows):
                month, visits, clients = self.rows[index]
                tip = f"{month.capitalize()}\nПосещений — {visits}"
                if not self.personal:
                    tip += f"\nУникальных клиентов — {clients}"
                self.setToolTip(tip)
            else:
                self.setToolTip("")
            self.update()

    def leaveEvent(self, event):
        self.hovered = -1
        self.update()

    def paintEvent(self, event):
        with QPainter(self) as p:
            self.panel(p)
            peak = max((n for _, n, _ in self.rows), default=0)
            if not peak:
                p.setPen(QColor(TEXT_MUTED))
                p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                           "Посещений за 12 месяцев нет")
                return

            step = (self.width() - 28) / len(self.rows)
            bottom = self.height() - 33
            height = bottom - 35
            center = Qt.AlignmentFlag.AlignCenter
            p.setPen(QColor(LINE))
            for i in range(4):
                y = round(bottom - i * height / 3)
                p.drawLine(16, y, self.width() - 16, y)

            for i, (month, value, _) in enumerate(self.rows):
                x = 14 + i * step
                w = min(46, step * .58)
                h = value / peak * height * self.progress
                active = i == self.hovered or value == peak
                bar = QRectF(x + (step - w) / 2, bottom - h, w, h)
                fill = QLinearGradient(bar.topLeft(), bar.bottomLeft())
                fill.setColorAt(0, QColor(TEXT if active else GLOW))
                fill.setColorAt(1, QColor(GLOW if active else ACCENT))
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(fill)
                if value:
                    p.drawRoundedRect(bar, 4, 4)
                p.setPen(QColor(TEXT))
                p.drawText(QRectF(x, bottom - h - 23, step, 21),
                           center, f"{value:,}".replace(",", " "))
                p.setPen(QColor(TEXT if active else TEXT_MUTED))
                p.drawText(QRectF(x, bottom + 3, step, 24),
                           center, month[:3].capitalize())
