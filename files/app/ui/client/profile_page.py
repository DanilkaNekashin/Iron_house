from PySide6.QtWidgets import (
    QFormLayout, QGroupBox, QLabel, QLineEdit, QPushButton, QVBoxLayout,
    QWidget,
)

from app.services import client as svc
from app.services import trainer as trainer_svc
from app.services.auth import CurrentUser
from app.services.users import ServiceError
from app.ui.widgets import show_error, show_info
from app.ui.phone import PhoneEdit


class ClientProfilePage(QWidget):
    def __init__(self, user: CurrentUser):
        super().__init__()
        self.user = user
        self._build_ui()
        self.reload()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(14)

        title = QLabel("Профиль")
        title.setProperty("h1", True)
        root.addWidget(title)

        info_box = QGroupBox("Личные данные")
        info = QFormLayout(info_box)
        info.setSpacing(8)

        self.fio = QLabel("—")
        info.addRow("ФИО", self.fio)
        self.login = QLabel("—")
        info.addRow("Логин", self.login)
        self.birth = QLabel("—")
        info.addRow("Дата рождения", self.birth)
        self.since = QLabel("—")
        info.addRow("В клубе с", self.since)

        hint = QLabel("ФИО изменяет администратор.")
        hint.setProperty("hint", True)
        info.addRow("", hint)

        root.addWidget(info_box)

        contacts_box = QGroupBox("Контакты")
        contacts = QFormLayout(contacts_box)
        contacts.setSpacing(8)

        self.phone = QLineEdit()
        contacts.addRow("Телефон", self.phone)
        self.email = QLineEdit()
        contacts.addRow("Email", self.email)

        save = QPushButton("Сохранить")
        save.clicked.connect(self.on_save)
        contacts.addRow("", save)

        root.addWidget(contacts_box)

        pwd_box = QGroupBox("Смена пароля")
        pwd = QFormLayout(pwd_box)
        pwd.setSpacing(8)

        self.old_pwd = QLineEdit()
        self.old_pwd.setEchoMode(QLineEdit.EchoMode.Password)
        pwd.addRow("Текущий пароль", self.old_pwd)

        self.new_pwd = QLineEdit()
        self.new_pwd.setEchoMode(QLineEdit.EchoMode.Password)
        pwd.addRow("Новый пароль", self.new_pwd)

        self.new_pwd2 = QLineEdit()
        self.new_pwd2.setEchoMode(QLineEdit.EchoMode.Password)
        pwd.addRow("Повторите", self.new_pwd2)

        change = QPushButton("Изменить пароль")
        change.setProperty("primary", True)
        change.clicked.connect(self.on_change_password)
        pwd.addRow("", change)

        root.addWidget(pwd_box)
        root.addStretch()

    def reload(self):
        p = svc.my_profile(self.user.id)
        self.fio.setText(p["full_name"])
        self.login.setText(p["login"])
        self.birth.setText(
            p["birth_date"].strftime("%d.%m.%Y") if p["birth_date"] else "—"
        )
        self.since.setText(p["created_at"].strftime("%d.%m.%Y"))
        self.phone.setText(p["phone"] or "")
        self.email.setText(p["email"] or "")

    def on_save(self):
        if not self.phone.is_valid():
            show_error(
                self, "Проверка", "Телефон должен содержать 11 цифр"
            )
            return
        try:
            trainer_svc.update_contacts(
                self.user.id, self.phone.text(), self.email.text()
            )
        except ServiceError as e:
            show_error(self, "Ошибка", str(e))
            return
        show_info(self, "Готово", "Контакты сохранены")

    def on_change_password(self):
        if self.new_pwd.text() != self.new_pwd2.text():
            show_error(self, "Проверка", "Пароли не совпадают")
            return
        try:
            trainer_svc.change_password(
                self.user.id, self.old_pwd.text(), self.new_pwd.text()
            )
        except ServiceError as e:
            show_error(self, "Ошибка", str(e))
            return
        self.old_pwd.clear()
        self.new_pwd.clear()
        self.new_pwd2.clear()
        show_info(self, "Готово", "Пароль изменён")