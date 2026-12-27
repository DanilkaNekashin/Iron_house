"""Фирменный знак и световой акцент при открытии окна."""

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QWidget

from app.ui.motion import Tween, enabled
from app.ui.theme import GLOW, TEXT, resource_path


class Crest(QWidget):
    def __init__(self, compact=False):
        super().__init__()
        self.compact = compact
        if compact:
            self.setFixedSize(52, 46)
        else:
            self.setFixedHeight(175)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.setAccessibleName("IRON HOUSE")
        self.phase = 1.
        self.animation = Tween(self, 890, self._frame)
        logo = QPixmap(resource_path("logo.png"))
        self.mask = logo.scaledToHeight(
            92 if compact else 280, Qt.TransformationMode.SmoothTransformation
        )

    def showEvent(self, event):
        super().showEvent(event)
        if not self.compact and enabled():
            self.animation.play()
        else:
            self.phase = 1.

    def hideEvent(self, event):
        self.animation.stop()
        super().hideEvent(event)

    def _frame(self, value):
        self.phase = value
        self.update()

    def paintEvent(self, event):
        with QPainter(self) as p:
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            p.translate(self.width() / 2, self.height() / 2)
            if not self.compact:
                scale = self.height() / 175
                p.scale(scale, scale)
                # Тонкие деления по краям эмблемы.
                p.save()
                for i in range(60):
                    if abs((i % 30) - 15) > 8:
                        p.setOpacity(.52 if i % 5 == 0 else .19)
                        p.setPen(QPen(QColor(GLOW), 1.25))
                        p.drawLine(QPointF(106, 0),
                                   QPointF(117 if i % 5 == 0 else 111, 0))
                    p.rotate(6)
                p.restore()
            if self.mask.isNull():
                return
            mark = self.mask.copy()
            w, h = mark.width(), mark.height()
            gradient = QLinearGradient(0, 0, w * .28, h)
            gradient.setColorAt(0, QColor(TEXT))
            gradient.setColorAt(.51, QColor(GLOW))
            gradient.setColorAt(1, QColor("#C94334"))
            with QPainter(mark) as layer:
                layer.setCompositionMode(
                    QPainter.CompositionMode.CompositionMode_SourceIn
                )
                layer.fillRect(mark.rect(), gradient)
                if self.phase < 1:
                    x = w * (self.phase * 2 - .6)
                    shine = QLinearGradient(x - 70, 0, x + 50, 32)
                    shine.setColorAt(0, QColor(255, 235, 204, 0))
                    shine.setColorAt(.5, QColor(255, 235, 204, 110))
                    shine.setColorAt(1, QColor(255, 235, 204, 0))
                    layer.setCompositionMode(
                        QPainter.CompositionMode.CompositionMode_SourceAtop
                    )
                    layer.fillRect(mark.rect(), shine)
            p.setOpacity(.5 + .5 * self.phase)
            factor = .94 + .06 * self.phase
            p.scale(factor, factor)
            p.drawPixmap(QRectF(-w / 4, -h / 4, w / 2, h / 2), mark,
                         QRectF(mark.rect()))
