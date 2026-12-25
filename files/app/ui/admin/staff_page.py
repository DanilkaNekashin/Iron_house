from PySide6.QtWidgets import (
    QCheckBox, QDialog, QHBoxLayout, QInputDialog, QLabel, QLineEdit,
    QPushButton, QVBoxLayout, QWidget,
)

from app.services import staff as svc
from app.services.auth import CurrentUser
from app.services.users import ServiceError
from app.ui.admin.staff_dialog import StaffDialog
from app.ui.widgets import DataTable, ask, show_error, show_info


class StaffPage(QWidget):
    def __init__(self, user: CurrentUser):
        super().__init__()
        self.user = user
        self._build_ui()
        self.reload()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(12)

        title = QLabel("Тренерский состав")
        title.setProperty("h1", True)
        root.addWidget(title)

        bar = QHBoxLayout()
        self.show_fired = QCheckBox("Показывать уволенных")
        self.show_fired.stateChanged.connect(self.reload)
        bar.addWidget(self.show_fired)
        bar.addStretch()

        hire = QPushButton("Нанять тренера")
        hire.setProperty("primary", True)
        hire.clicked.connect(self.on_hire)
        bar.addWidget(hire)

        edit = QPushButton("Изменить")
        edit.clicked.connect(self.on_edit)
        bar.addWidget(edit)

        pwd = QPushButton("Сбросить пароль")
        pwd.clicked.connect(self.on_reset_password)
        bar.addWidget(pwd)

        self.fire_btn = QPushButton("Уволить")
        self.fire_btn.clicked.connect(self.on_fire)
        bar.addWidget(self.fire_btn)

        root.addLayout(bar)

        self.table = DataTable(
            ["Тренер", "Логин", "Специализация", "Стаж", "Оплата",
             "Занятий", "Работает с", "Статус"],
            stretch_column=2,
        )
        self.table.doubleClicked.connect(self.on_edit)
        root.addWidget(self.table, stretch=1)

        self.status = QLabel("")
        self.status.setProperty("hint", True)
        root.addWidget(self.status)

    def reload(self):
        rows = svc.list_staff(include_fired=self.show_fired.isChecked())
        data = []
        for r in rows:
            if r.payment_type == "salary":
                pay = f"оклад {r.salary:,.0f} ₽".replace(",", " ")
            else:
                pay = (
                    f"{r.personal_price:,.0f} ₽ · клубу {r.club_share}%"
                    .replace(",", " ")
                )
            name = r.full_name + ("  ★ главный" if r.is_head else "")
            data.append((
                name, r.login, r.specialization or "—",
                f"{r.experience_years} лет" if r.experience_years else "—",
                pay, r.sessions_count,
                r.hired_at.strftime("%d.%m.%Y") if r.hired_at else "—",
                "Работает" if r.is_active else "Уволен",
            ))
        self.table.fill(data, row_ids=[r.id for r in rows])
        self._rows = rows
        active = sum(1 for r in rows if r.is_active)
        self.status.setText(f"Тренеров работает: {active}")

    def _selected(self):
        profile_id = self.table.selected_id()
        if profile_id is None:
            show_info(self, "Выбор", "Выберите тренера")
        return profile_id

    def _find(self, profile_id):
        return next((r for r in self._rows if r.id == profile_id), None)

    def on_hire(self):
        dialog = StaffDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            svc.hire_trainer(
                self.user.id, dialog.get_data(), dialog.get_password()
            )
        except ServiceError as e:
            show_error(self, "Ошибка", str(e))
            return
        show_info(self, "Готово", "Тренер принят на работу")
        self.reload()

    def on_edit(self):
        profile_id = self._selected()
        if profile_id is None:
            return
        data = svc.get_staff(profile_id)
        dialog = StaffDialog(self, data=data)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            svc.update_staff(self.user.id, profile_id, dialog.get_data())
        except ServiceError as e:
            show_error(self, "Ошибка", str(e))
            return
        self.reload()

    def on_reset_password(self):
        profile_id = self._selected()
        if profile_id is None:
            return
        new_password, ok = QInputDialog.getText(
            self, "Сброс пароля", "Новый пароль:",
            QLineEdit.EchoMode.Password,
        )
        if not ok:
            return
        try:
            svc.reset_staff_password(self.user.id, profile_id, new_password)
        except ServiceError as e:
            show_error(self, "Ошибка", str(e))
            return
        show_info(self, "Готово", "Пароль изменён")

    def on_fire(self):
        profile_id = self._selected()
        if profile_id is None:
            return
        row = self._find(profile_id)

        if not row.is_active:
            reply = ask(self, "Восстановление",
                f"Восстановить {row.full_name} на работе?")
            if not reply:
                return
            try:
                svc.rehire_trainer(self.user.id, profile_id)
            except ServiceError as e:
                show_error(self, "Ошибка", str(e))
                return
            self.reload()
            return

        reply = ask(self, "Увольнение",
            f"Уволить {row.full_name}?\n\n"
            "Учётная запись будет заблокирована, "
            "свободные слоты удалены. История занятий сохранится.")
        if not reply:
            return
        try:
            svc.fire_trainer(self.user.id, profile_id)
        except ServiceError as e:
            show_error(self, "Не получилось", str(e))
            return
        show_info(self, "Готово", "Тренер уволен")
        self.reload()