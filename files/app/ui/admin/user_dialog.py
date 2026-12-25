from datetime import date
from decimal import Decimal

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDateEdit, QDialog, QDialogButtonBox, QDoubleSpinBox,
    QFormLayout, QGroupBox, QLineEdit, QSpinBox, QVBoxLayout,
)
from app.ui.phone import PhoneEdit
from app.ui.widgets import show_error

class UserDialog(QDialog):
    """Создание и редактирование пользователя."""

    def __init__(self, parent=None, data: dict | None = None):
        super().__init__(parent)
        self.is_edit = data is not None
        self.data = data or {}
        self.setWindowTitle(
            "Редактирование пользователя" if self.is_edit
            else "Новый пользователь"
        )
        self.setMinimumWidth(420)
        self._build_ui()
        if self.is_edit:
            self._load()

    def _build_ui(self):
        root = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(8)

        self.role = QComboBox()
        self.role.addItem("Клиент", "client")
        self.role.addItem("Тренер", "trainer")
        self.role.addItem("Администратор", "admin")
        self.role.currentIndexChanged.connect(self._on_role_changed)
        form.addRow("Роль", self.role)

        self.login = QLineEdit()
        form.addRow("Логин", self.login)

        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.password.setPlaceholderText("минимум 4 символа")
        self.password_row_label = "Пароль"
        form.addRow(self.password_row_label, self.password)

        self.last_name = QLineEdit()
        form.addRow("Фамилия", self.last_name)
        self.first_name = QLineEdit()
        form.addRow("Имя", self.first_name)
        self.middle_name = QLineEdit()
        form.addRow("Отчество", self.middle_name)

        self.phone = PhoneEdit()
        form.addRow("Телефон", self.phone)
        self.email = QLineEdit()
        form.addRow("Email", self.email)

        self.birth_date = QDateEdit()
        self.birth_date.setCalendarPopup(True)
        self.birth_date.setDisplayFormat("dd.MM.yyyy")
        self.birth_date.setDate(QDate(2000, 1, 1))
        form.addRow("Дата рождения", self.birth_date)

        root.addLayout(form)

        # --- блок тренера ---
        self.trainer_box = QGroupBox("Данные тренера")
        tform = QFormLayout(self.trainer_box)

        self.specialization = QLineEdit()
        tform.addRow("Специализация", self.specialization)

        self.experience = QSpinBox()
        self.experience.setRange(0, 60)
        tform.addRow("Стаж, лет", self.experience)

        self.is_head = QCheckBox("Главный тренер секции ТА")
        tform.addRow("", self.is_head)

        self.payment_type = QComboBox()
        self.payment_type.addItem("За тренировку", "per_session")
        self.payment_type.addItem("Оклад", "salary")
        self.payment_type.currentIndexChanged.connect(self._on_payment_changed)
        tform.addRow("Оплата труда", self.payment_type)

        self.personal_price = QDoubleSpinBox()
        self.personal_price.setRange(0, 100000)
        self.personal_price.setDecimals(2)
        self.personal_price.setSuffix(" ₽")
        self.personal_price.setValue(1000)
        tform.addRow("Цена персоналки", self.personal_price)

        self.salary = QDoubleSpinBox()
        self.salary.setRange(0, 1000000)
        self.salary.setDecimals(2)
        self.salary.setSuffix(" ₽")
        self.salary.setValue(60000)
        tform.addRow("Оклад", self.salary)

        self.hired_at = QDateEdit()
        self.hired_at.setCalendarPopup(True)
        self.hired_at.setDisplayFormat("dd.MM.yyyy")
        self.hired_at.setDate(QDate.currentDate())
        tform.addRow("Дата приёма", self.hired_at)

        root.addWidget(self.trainer_box)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(
            QDialogButtonBox.StandardButton.Save
        ).setText("Сохранить")
        buttons.button(
            QDialogButtonBox.StandardButton.Cancel
        ).setText("Отмена")
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

        self._on_role_changed()
        self._on_payment_changed()

    def _on_role_changed(self):
        is_trainer = self.role.currentData() == "trainer"
        self.trainer_box.setVisible(is_trainer)
        self.adjustSize()

    def _on_payment_changed(self):
        per_session = self.payment_type.currentData() == "per_session"
        self.personal_price.setEnabled(per_session)
        self.salary.setEnabled(not per_session)

    def _load(self):
        d = self.data
        idx = self.role.findData(d["role"])
        self.role.setCurrentIndex(idx)
        self.role.setEnabled(False)

        self.login.setText(d["login"])
        self.login.setEnabled(False)

        self.password.setVisible(False)
        self.password.setEnabled(False)
        form: QFormLayout = self.layout().itemAt(0).layout()
        label = form.labelForField(self.password)
        if label:
            label.setVisible(False)

        self.last_name.setText(d["last_name"])
        self.first_name.setText(d["first_name"])
        self.middle_name.setText(d["middle_name"] or "")
        self.phone.setText(d["phone"] or "")
        self.email.setText(d["email"] or "")
        if d["birth_date"]:
            self.birth_date.setDate(QDate(d["birth_date"]))

        p = d.get("profile")
        if p:
            self.specialization.setText(p["specialization"] or "")
            self.experience.setValue(p["experience_years"] or 0)
            self.is_head.setChecked(p["is_head"])
            i = self.payment_type.findData(p["payment_type"])
            self.payment_type.setCurrentIndex(i)
            if p["personal_price"] is not None:
                self.personal_price.setValue(float(p["personal_price"]))
            if p["salary"] is not None:
                self.salary.setValue(float(p["salary"]))
            if p["hired_at"]:
                self.hired_at.setDate(QDate(p["hired_at"]))

    def _on_accept(self):
        if not self.last_name.text().strip():
            show_error(self, "Проверка", "Укажите фамилию")
            return
        if not self.first_name.text().strip():
            show_error(self, "Проверка", "Укажите имя")
            return
        if not self.is_edit:
            if not self.login.text().strip():
                show_error(self, "Проверка", "Укажите логин")
                return
            if len(self.password.text()) < 4:
                show_error(
                    self, "Проверка",
                    "Пароль должен быть не короче 4 символов",
                )
                return
            if not self.phone.is_valid():
                show_error(
                    self, "Проверка", "Телефон должен содержать 11 цифр"
                )
                return
        self.accept()

    def get_data(self) -> dict:
        result = {
            "login": self.login.text(),
            "role": self.role.currentData(),
            "last_name": self.last_name.text(),
            "first_name": self.first_name.text(),
            "middle_name": self.middle_name.text(),
            "phone": self.phone.text(),
            "email": self.email.text(),
            "birth_date": self.birth_date.date().toPython(),
        }
        if result["role"] == "trainer":
            payment_type = self.payment_type.currentData()
            result["profile"] = {
                "specialization": self.specialization.text(),
                "experience_years": self.experience.value(),
                "is_head": self.is_head.isChecked(),
                "payment_type": payment_type,
                "personal_price": Decimal(
                    str(self.personal_price.value())
                ),
                "salary": Decimal(str(self.salary.value())),
                "hired_at": self.hired_at.date().toPython(),
            }
        return result

    def get_password(self) -> str:
        return self.password.text()