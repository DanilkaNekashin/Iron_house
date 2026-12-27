from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QMainWindow,
    QPushButton, QScrollArea, QStackedWidget, QVBoxLayout, QWidget,
)

from app.config import APP_NAME
from app.services.auth import CurrentUser
from app.ui.brand import Crest
from app.ui.motion import Reveal, Tween, decorate, motion_switch, symbol
from app.ui.theme import COMPACT_QSS
from app.ui.widgets import HeaderClock, ask

ROLE_TITLES = {
    "admin": "Администратор",
    "trainer": "Тренер",
    "client": "Клиент",
}


# Иконки для общих разделов всех кабинетов.
ICONS = {
    "Пользователи": 0xE716, "Тренеры": 0xE77B, "Абонементы": 0xE8D4,
    "Регистрация прихода": 0xE73E, "Расписание": 0xE787,
    "Конструктор расписания": 0xE70F, "Секция ТА": 0xE735,
    "Оплаты": 0xE8C7, "Справочники": 0xE8F1, "Отчёты": 0xE9D2,
    "Журнал действий": 0xE81C, "Моё расписание": 0xE787,
    "Мои клиенты": 0xE716, "Свободные слоты": 0xE823,
    "Статистика": 0xE9D2, "Профиль": 0xE77B,
    "Мой абонемент": 0xE8D4, "Расписание занятий": 0xE787,
    "Мои записи": 0xE73E, "Персональные тренировки": 0xE716,
    "История посещений": 0xE81C,
}


class Navigation(QListWidget):
    def __init__(self):
        super().__init__()
        self.setProperty("nav", True)
        self.setFixedWidth(254)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setIconSize(QSize(19, 19))
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.marker = QFrame(self.viewport())
        self.marker.setObjectName("marker")
        self.marker.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents
        )
        self.marker.setFixedSize(3, 22)
        self.slide = Tween(self, 200, self._move)
        self.currentRowChanged.connect(self._select)
        self.verticalScrollBar().valueChanged.connect(self.align_marker)

    def _move(self, y):
        self.marker.move(2, round(y))

    def _target(self):
        return self.visualItemRect(self.currentItem()).center().y() - 10

    def _select(self, row):
        if self.isVisible() and row >= 0:
            self.slide.play(self.marker.y(), self._target())

    def align_marker(self, *_):
        if self.currentItem():
            self.slide.stop()
            self._move(self._target())

    def showEvent(self, event):
        super().showEvent(event)
        self.align_marker()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.align_marker()


class BaseMainWindow(QMainWindow):
    """Каркас: шапка, боковое меню, область контента."""

    logged_out = Signal()

    def __init__(self, user: CurrentUser):
        super().__init__()
        self.user = user
        role_title = ROLE_TITLES.get(user.role, user.role)
        if user.is_head_trainer:
            role_title = "Главный тренер"
        self.setWindowTitle(f"{APP_NAME} — {role_title}")
        area = self.screen().availableGeometry()
        self.resize(min(1280, area.width() - 20),
                    min(780, area.height() - 52))
        self._compact = None
        if area.width() < 1290 or area.height() < 780:
            self.setWindowState(Qt.WindowState.WindowMaximized)
        self._build_ui(role_title)
        self.add_pages()
        if self.menu.count():
            self.menu.setCurrentRow(0)
        decorate(self)

    def _build_ui(self, role_title: str):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # --- шапка ---
        header = QFrame()
        self.header = header
        header.setObjectName("header")
        header.setFixedHeight(68)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(17, 0, 20, 0)
        hl.setSpacing(12)
        hl.addWidget(Crest(compact=True))

        name = QLabel(APP_NAME)
        name.setObjectName("wordmark")
        hl.addWidget(name)
        hl.addSpacing(14)
        hl.addWidget(HeaderClock())
        hl.addStretch()

        hl.addWidget(motion_switch())
        hl.addSpacing(12)
        initials = "".join(part[0] for part in self.user.full_name.split()[:2])
        avatar = QLabel(initials.upper())
        avatar.setObjectName("avatar")
        avatar.setFixedSize(36, 36)
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hl.addWidget(avatar)
        info = QVBoxLayout()
        info.setSpacing(0)
        who = QLabel(self.user.full_name)
        who.setObjectName("identity")
        role = QLabel(role_title)
        role.setObjectName("role")
        info.addStretch()
        info.addWidget(who)
        info.addWidget(role)
        info.addStretch()
        hl.addLayout(info)

        logout = QPushButton("Выйти")
        logout.setCursor(Qt.CursorShape.PointingHandCursor)
        logout.clicked.connect(self._on_logout)
        hl.addSpacing(14)
        hl.addWidget(logout)

        root.addWidget(header)

        # --- тело ---
        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        self.menu = Navigation()
        body.addWidget(self.menu)

        self.pages = QStackedWidget()
        body.addWidget(self.pages, stretch=1)

        root.addLayout(body, stretch=1)
        self.menu.currentRowChanged.connect(self.pages.setCurrentIndex)

        self.reveal = Reveal(self.pages)
        self.pages.currentChanged.connect(self.reveal.start)

    def add_page(self, title: str, widget: QWidget):
        item = QListWidgetItem(title, self.menu)
        if title in ICONS:
            item.setIcon(symbol(ICONS[title], 19))
        item.setToolTip(title)
        # На маленьких экранах прокручивается только текущая страница.
        pane = QScrollArea()
        pane.setFrameShape(QFrame.Shape.NoFrame)
        pane.setWidgetResizable(True)
        pane.setWidget(widget)
        self.pages.addWidget(pane)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if not hasattr(self, "pages"):
            return
        compact = self.width() < 1220 or self.height() < 710
        if compact == self._compact:
            return
        self._compact = compact
        self.header.setFixedHeight(56 if compact else 68)
        self.menu.setFixedWidth(222 if compact else 254)
        self.setStyleSheet(COMPACT_QSS if compact else "")
        for i in range(self.pages.count()):
            page = self.pages.widget(i).widget()
            layout = page.layout()
            if layout and not hasattr(page, "_normal_layout"):
                page._normal_layout = (layout.contentsMargins(), layout.spacing())
            if layout:
                margins, spacing = page._normal_layout
                if compact:
                    layout.setContentsMargins(14, 10, 14, 10)
                    layout.setSpacing(8)
                else:
                    layout.setContentsMargins(margins)
                    layout.setSpacing(spacing)
        self.menu.align_marker()

    def add_pages(self):
        raise NotImplementedError

    def _on_logout(self):
        reply = ask(self, "Выход", "Выйти из системы?")
        if reply:
            # закрываемся до сигнала: на нём main.py обнуляет ссылку на окно
            self.close()
            self.logged_out.emit()
