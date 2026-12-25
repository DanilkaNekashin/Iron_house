from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox, QHBoxLayout, QInputDialog, QLabel, QLineEdit, QPushButton,
    QVBoxLayout, QWidget,
)

from app.services import users as svc
from app.services.auth import CurrentUser
from app.ui.admin.user_dialog import UserDialog
from app.ui.widgets import DataTable, show_error, show_info


class UsersPage(QWidget):
    def __init__(self, user: CurrentUser):
        super().__init__()
        self.user = user
        self._build_ui()
        self.reload()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(12)

        title = QLabel("Пользователи")
        title.setStyleSheet("font-size: 18px; font-weight: bold;")
        root.addWidget(title)

        bar = QHBoxLayout()

        self.search = QLineEdit()
        self.search.setPlaceholderText("Поиск по фамилии, логину, телефону")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.reload)
        bar.addWidget(self.search, stretch=1)

        self.role_filter = QComboBox()
        self.role_filter.addItem("Все роли", None)
        self.role_filter.addItem("Клиенты", "client")
        self.role_filter.addItem("Тренеры", "trainer")
        self.role_filter.addItem("Администраторы", "admin")
        self.role_filter.currentIndexChanged.connect(self.reload)
        bar.addWidget(self.role_filter)

        add_btn = QPushButton("Добавить")
        add_btn.setProperty("primary", True)
        add_btn.clicked.connect(self.on_add)
        bar.addWidget(add_btn)

        root.addLayout(bar)

        self.table = DataTable(
            ["Логин", "ФИО", "Роль", "Телефон", "Email", "Статус"],
            stretch_column=1,
        )
        self.table.doubleClicked.connect(self.on_edit)
        root.addWidget(self.table, stretch=1)

        actions = QHBoxLayout()
        actions.addStretch()

        edit_btn = QPushButton("Редактировать")
        edit_btn.clicked.connect(self.on_edit)
        actions.addWidget(edit_btn)

        pwd_btn = QPushButton("Сбросить пароль")
        pwd_btn.clicked.connect(self.on_reset_password)
        actions.addWidget(pwd_btn)

        self.block_btn = QPushButton("Заблокировать")
        self.block_btn.clicked.connect(self.on_toggle_active)
        actions.addWidget(self.block_btn)

        root.addLayout(actions)

        self.status = QLabel("")
        self.status.setStyleSheet("color: #7f8c8d;")
        root.addWidget(self.status)

    def reload(self):
        rows = svc.list_users(
            search=self.search.text(),
            role=self.role_filter.currentData(),
        )
        self.table.fill(
            [
                (
                    r.login, r.full_name, r.role, r.phone or "—",
                    r.email or "—",
                    "Активен" if r.is_active else "Заблокирован",
                )
                for r in rows
            ],
            row_ids=[r.id for r in rows],
        )
        self.status.setText(f"Всего записей: {len(rows)}")

    def _selected(self) -> int | None:
        user_id = self.table.selected_id()
        if user_id is None:
            show_info(
                self, "Выбор", "Выберите пользователя в таблице"
            )
        return user_id

    def on_add(self):
        dialog = UserDialog(self)
        if dialog.exec() != UserDialog.DialogCode.Accepted:
            return
        try:
            svc.create_user(
                self.user.id, dialog.get_data(), dialog.get_password()
            )
        except svc.ServiceError as e:
            show_error(self, "Ошибка", str(e))
            return
        self.reload()

    def on_edit(self):
        user_id = self._selected()
        if user_id is None:
            return
        data = svc.get_user(user_id)
        dialog = UserDialog(self, data=data)
        if dialog.exec() != UserDialog.DialogCode.Accepted:
            return
        try:
            svc.update_user(self.user.id, user_id, dialog.get_data())
        except svc.ServiceError as e:
            show_error(self, "Ошибка", str(e))
            return
        self.reload()

    def on_reset_password(self):
        user_id = self._selected()
        if user_id is None:
            return
        new_password, ok = QInputDialog.getText(
            self, "Сброс пароля", "Новый пароль:",
            QLineEdit.EchoMode.Password,
        )
        if not ok:
            return
        try:
            svc.reset_password(self.user.id, user_id, new_password)
        except svc.ServiceError as e:
            show_error(self, "Ошибка", str(e))
            return
        show_info(self, "Готово", "Пароль изменён")

    def on_toggle_active(self):
        user_id = self._selected()
        if user_id is None:
            return
        try:
            is_active = svc.toggle_active(self.user.id, user_id)
        except svc.ServiceError as e:
            show_error(self, "Ошибка", str(e))
            return
        state = "разблокирован" if is_active else "заблокирован"
        show_info(self, "Готово", f"Пользователь {state}")
        self.reload()