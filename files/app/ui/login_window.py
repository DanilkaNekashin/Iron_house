from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget,
)

from app.config import APP_NAME
from app.services.auth import AuthError, login
from app.ui.theme import resource_path
from app.ui.widgets import show_error


class LoginWindow(QWidget):
    """Окно входа в систему."""

    logged_in = Signal(object)

    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} — Вход")
        self.setFixedWidth(400)
        self.setMinimumHeight(520)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(48, 30, 48, 28)
        layout.setSpacing(10)

        logo = QLabel()
        pixmap = QPixmap(resource_path("logo.png"))
        if not pixmap.isNull():
            logo.setPixmap(pixmap.scaledToHeight(
                150, Qt.TransformationMode.SmoothTransformation
            ))
        else:
            logo.setText(APP_NAME)
            logo.setProperty("h1", True)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(logo)

        subtitle = QLabel("Система управления залом")
        subtitle.setProperty("muted", True)
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(subtitle)

        layout.addSpacing(22)

        login_label = QLabel("Логин")
        login_label.setProperty("hint", True)
        layout.addWidget(login_label)
        self.login_input = QLineEdit()
        self.login_input.setPlaceholderText("Введите логин")
        self.login_input.setMinimumHeight(36)
        layout.addWidget(self.login_input)

        layout.addSpacing(6)

        pwd_label = QLabel("Пароль")
        pwd_label.setProperty("hint", True)
        layout.addWidget(pwd_label)
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Введите пароль")
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_input.setMinimumHeight(36)
        layout.addWidget(self.password_input)

        layout.addSpacing(18)

        self.login_button = QPushButton("Войти")
        self.login_button.setProperty("primary", True)
        self.login_button.setMinimumHeight(40)
        self.login_button.setCursor(Qt.CursorShape.PointingHandCursor)
        layout.addWidget(self.login_button)

        self.error_label = QLabel("")
        self.error_label.setProperty("error", True)
        self.error_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.error_label.setWordWrap(True)
        self.error_label.setMinimumHeight(34)
        layout.addWidget(self.error_label)

        layout.addStretch()

        self.login_button.clicked.connect(self._on_login)
        self.password_input.returnPressed.connect(self._on_login)
        self.login_input.returnPressed.connect(
            lambda: self.password_input.setFocus()
        )

    def _on_login(self):
        self.error_label.setText("")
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