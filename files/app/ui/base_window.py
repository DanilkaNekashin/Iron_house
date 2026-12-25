from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QMainWindow,
    QPushButton, QStackedWidget, QVBoxLayout, QWidget,
)

from app.config import APP_NAME
from app.services.auth import CurrentUser
from app.ui.theme import ACCENT, BG, BORDER, TEXT_MUTED, resource_path
from app.ui.widgets import HeaderClock, ask

ROLE_TITLES = {
    "admin": "Администратор",
    "trainer": "Тренер",
    "client": "Клиент",
}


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
        self.resize(1180, 740)
        self._build_ui(role_title)
        self.add_pages()
        if self.menu.count():
            self.menu.setCurrentRow(0)

    def _build_ui(self, role_title: str):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # --- шапка ---
        header = QFrame()
        header.setFixedHeight(60)
        header.setStyleSheet(
            f"background-color: {BG}; border-bottom: 1px solid {BORDER};"
        )
        hl = QHBoxLayout(header)
        hl.setContentsMargins(18, 0, 18, 0)
        hl.setSpacing(10)

        logo = QLabel()
        pixmap = QPixmap(resource_path("logo.png"))
        if not pixmap.isNull():
            logo.setPixmap(pixmap.scaledToHeight(
                38, Qt.TransformationMode.SmoothTransformation
            ))
        hl.addWidget(logo)

        name = QLabel(APP_NAME)
        name.setStyleSheet(
            f"color: {ACCENT}; font-size: 17px; font-weight: 600;"
            " letter-spacing: 1px; background: transparent;"
        )
        hl.addWidget(name)

        hl.addSpacing(10)
        hl.addWidget(HeaderClock())

        hl.addStretch()

        who = QLabel(f"{self.user.full_name}   ·   {role_title}")
        who.setStyleSheet(
            f"color: {TEXT_MUTED}; background: transparent;"
        )
        hl.addWidget(who)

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

        self.menu = QListWidget()
        self.menu.setProperty("nav", True)
        self.menu.setFixedWidth(230)
        self.menu.setCursor(Qt.CursorShape.PointingHandCursor)
        body.addWidget(self.menu)

        self.pages = QStackedWidget()
        body.addWidget(self.pages, stretch=1)

        root.addLayout(body, stretch=1)
        self.menu.currentRowChanged.connect(self.pages.setCurrentIndex)

        self.statusBar().showMessage("Готово")

    def add_page(self, title: str, widget: QWidget):
        QListWidgetItem(title, self.menu)
        self.pages.addWidget(widget)

    def add_pages(self):
        raise NotImplementedError

    def _on_logout(self):
        reply = ask(self, "Выход", "Выйти из системы?")
        if reply:
            # закрываемся до сигнала: на нём main.py обнуляет ссылку на окно
            self.close()
            self.logged_out.emit()