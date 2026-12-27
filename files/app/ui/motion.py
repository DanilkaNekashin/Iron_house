"""Короткие эффекты интерфейса. Анимация никогда не блокирует ввод."""

from PySide6.QtCore import (
    QEasingCurve, QEvent, QSettings, Qt, QVariantAnimation,
)
from PySide6.QtGui import QColor, QFont, QFontDatabase, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication, QPushButton, QTabWidget, QWidget,
)

from app.ui.theme import BG, TEXT


def symbol(code, size=17, color=TEXT):
    """Системные значки Windows. Без шрифта остаётся текст кнопки."""
    face = "Segoe MDL2 Assets"
    if face not in QFontDatabase.families():
        return QIcon()
    image = QPixmap(size * 2, size * 2)
    image.fill(Qt.GlobalColor.transparent)
    font = QFont(face)
    font.setPixelSize(size * 2 - 2)
    with QPainter(image) as p:
        p.setFont(font)
        p.setPen(QColor(color))
        p.drawText(image.rect(), Qt.AlignmentFlag.AlignCenter, chr(code))
    image.setDevicePixelRatio(2)
    return QIcon(image)


def enabled():
    return QApplication.instance().property("motion") is not False


def motion_switch():
    settings = QSettings("IronHouse", "IronHouse")
    active = settings.value("ui/animations", True, type=bool)
    QApplication.instance().setProperty("motion", active)
    button = QPushButton("Анимация")
    button.setObjectName("motion")
    button.setCheckable(True)
    button.setChecked(active)
    button.setIcon(symbol(0xE945))
    button.setCursor(Qt.CursorShape.PointingHandCursor)

    def update_tip(on):
        action = "Отключить" if on else "Включить"
        button.setToolTip(action + " анимацию интерфейса")

    def toggle(on):
        QApplication.instance().setProperty("motion", on)
        settings.setValue("ui/animations", on)
        if not on:
            for effect in button.window().findChildren(Tween):
                effect.setCurrentTime(effect.duration())
        update_tip(on)

    update_tip(active)
    button.toggled.connect(toggle)
    return button


class Tween(QVariantAnimation):
    def __init__(self, parent, duration, callback):
        super().__init__(parent)
        self.setDuration(duration)
        self.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.valueChanged.connect(callback)

    def play(self, start=0., end=1.):
        self.stop()
        self.setStartValue(float(start))
        self.setEndValue(float(end))
        self.start()
        if not enabled():
            self.setCurrentTime(self.duration())


class Reveal(QWidget):
    """Мягкое появление содержимого без копирования больших таблиц."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.hide()
        self.alpha = 0.
        self.animation = Tween(self, 190, self._frame)
        self.animation.finished.connect(self.hide)

    def start(self, *_):
        parent = self.parentWidget()
        if not enabled() or not parent.isVisible():
            self.hide()
            return
        self.setGeometry(parent.rect())
        self.raise_()
        self.show()
        self.animation.play(.86, 0.)

    def _frame(self, alpha):
        self.alpha = alpha
        self.update()

    def paintEvent(self, event):
        with QPainter(self) as p:
            p.setOpacity(self.alpha)
            p.fillRect(self.rect(), QColor(BG))


class ButtonLight(QWidget):
    """Подсветка поверх штатной кнопки, без изменения её размеров."""

    def __init__(self, button):
        super().__init__(button)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.hide()
        self.alpha = 0.
        self.animation = Tween(self, 160, self._frame)
        button.installEventFilter(self)

    def _frame(self, value):
        self.alpha = value
        if value == 0 and self.animation.endValue() == 0:
            self.hide()
        self.update()

    def eventFilter(self, button, event):
        kind = event.type()
        if kind == QEvent.Type.Enter and button.isEnabled() and enabled():
            self.setGeometry(button.rect())
            self.animation.play(self.alpha, .12)
            self.show()
        elif kind == QEvent.Type.Leave and self.isVisible():
            self.animation.play(self.alpha, 0.)
        elif kind in (QEvent.Type.Hide, QEvent.Type.EnabledChange):
            self.animation.stop()
            self.alpha = 0.
            self.hide()
        return False

    def paintEvent(self, event):
        with QPainter(self) as p:
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.setOpacity(self.alpha)
            p.setBrush(QColor(TEXT))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawRoundedRect(self.rect(), 6, 6)


def decorate(window):
    for button in window.findChildren(QPushButton):
        ButtonLight(button)
    for tabs in window.findChildren(QTabWidget):
        # Переход касается только области под вкладками.
        for i in range(tabs.count()):
            panel = tabs.widget(i)
            tabs.currentChanged.connect(Reveal(panel).start)
