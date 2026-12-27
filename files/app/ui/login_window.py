from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QPainter, QRadialGradient
from PySide6.QtWidgets import (
    QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget,
)

from app.config import APP_NAME
from app.services.auth import AuthError, login
from app.ui.brand import Crest
from app.ui.motion import decorate, enabled, motion_switch, symbol
from app.ui.theme import BG, SURFACE_LG
from app.ui.widgets import show_error


class LoginWindow(QWidget):
    """Окно входа в систему."""

    logged_in = Signal(object)

    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} — Вход")
        self.setObjectName("login")
        self.setFixedWidth(424)
        self.short = self.screen().availableGeometry().height() < 665
        self.setMinimumHeight(480 if self.short else 570)
        self._build_ui()
        decorate(self)

    def paintEvent(self, event):
        light = QRadialGradient(self.width() / 2, 70, 275)
        light.setColorAt(0, QColor(SURFACE_LG))
        light.setColorAt(1, QColor(BG))
        with QPainter(self) as p:
            p.fillRect(self.rect(), light)

    def showEvent(self, event):
        self.motion.setChecked(enabled())
        self.login_input.setFocus()
        super().showEvent(event)

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(44, 14, 44, 18)
        layout.setSpacing(7)

        crest = Crest()
        if self.short:
            crest.setFixedHeight(112)
            layout.setSpacing(4)
        layout.addWidget(crest)
        heading = QLabel("Вход в систему")
        heading.setObjectName("loginHeading")
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(heading)

        subtitle = QLabel("Спортивный зал IRON HOUSE")
        subtitle.setProperty("muted", True)
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(subtitle)

        layout.addSpacing(16)

        login_label = QLabel("Логин")
        login_label.setProperty("hint", True)
        layout.addWidget(login_label)
        self.login_input = QLineEdit()
        self.login_input.setPlaceholderText("Введите логин")
        self.login_input.setMinimumHeight(42)
        self.login_input.addAction(
            symbol(0xE77B), QLineEdit.ActionPosition.LeadingPosition
        )
        layout.addWidget(self.login_input)

        layout.addSpacing(6)

        pwd_label = QLabel("Пароль")
        pwd_label.setProperty("hint", True)
        layout.addWidget(pwd_label)
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Введите пароль")
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_input.setMinimumHeight(42)
        self.password_input.addAction(
            symbol(0xE72E), QLineEdit.ActionPosition.LeadingPosition
        )
        eye = self.password_input.addAction(
            symbol(0xE7B3), QLineEdit.ActionPosition.TrailingPosition
        )
        eye.setCheckable(True)
        eye.setToolTip("Показать пароль")

        def show_password(visible):
            self.password_input.setEchoMode(
                QLineEdit.EchoMode.Normal if visible
                else QLineEdit.EchoMode.Password
            )
            eye.setToolTip("Скрыть пароль" if visible else "Показать пароль")

        eye.toggled.connect(show_password)
        self.password_toggle = eye
        layout.addWidget(self.password_input)

        layout.addSpacing(18)

        self.login_button = QPushButton("Войти")
        self.login_button.setProperty("primary", True)
        self.login_button.setObjectName("signIn")
        self.login_button.setMinimumHeight(44)
        self.login_button.setCursor(Qt.CursorShape.PointingHandCursor)
        layout.addWidget(self.login_button)

        self.error_label = QLabel("")
        self.error_label.setProperty("error", True)
        self.error_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.error_label.setWordWrap(True)
        self.error_label.setMinimumHeight(34)
        layout.addWidget(self.error_label)

        layout.addStretch()
        self.motion = motion_switch()
        layout.addWidget(self.motion, 0, Qt.AlignmentFlag.AlignHCenter)

        self.login_button.clicked.connect(self._on_login)
        self.password_input.returnPressed.connect(self._on_login)
        self.login_input.returnPressed.connect(
            lambda: self.password_input.setFocus()
        )

    def _on_login(self):
        self.error_label.setText("")
        self.password_toggle.setChecked(False)
        self.login_button.setEnabled(False)
        try:
            user = login(self.login_input.text(), self.password_input.text())
        except AuthError as e:
            self.error_label.setText(str(e))
            self.password_input.clear()
            self.password_input.setFocus()
            return
        except Exception as e:
            show_error(
                self, "Ошибка",
                f"Не удалось подключиться к базе данных.\n\n{e}",
            )
            return
        finally:
            self.login_button.setEnabled(True)

        self.logged_in.emit(user)
