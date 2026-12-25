from datetime import date
from decimal import Decimal

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDateEdit, QDialog, QDialogButtonBox, QDoubleSpinBox,
    QFormLayout, QLabel, QLineEdit, QSpinBox, QTextEdit, QVBoxLayout,
)

from app.ui.phone import PhoneEdit
from app.ui.widgets import show_error


class StaffDialog(QDialog):
    def __init__(self, parent=None, data: dict | None = None,
                 allow_head: bool = True):
        super().__init__(parent)
        self.is_edit = data is not None
        self.data = data or {}
        self.allow_head = allow_head
        self.setWindowTitle(
            "Данные тренера" if self.is_edit else "Приём на работу"
        )
        self.setMinimumWidth(460)
        self._build_ui()
        if self.is_edit:
            self._load()

    def _build_ui(self):
        root = QVBoxLayout(self)
        self.form = QFormLayout()
        self.form.setSpacing(9)

        self.login = QLineEdit()
        self.form.addRow("Логин", self.login)

        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.password.setPlaceholderText("минимум 4 символа")
        self.form.addRow("Пароль", self.password)

        self.last_name = QLineEdit()
        self.form.addRow("Фамилия", self.last_name)
        self.first_name = QLineEdit()
        self.form.addRow("Имя", self.first_name)
        self.middle_name = QLineEdit()
        self.form.addRow("Отчество", self.middle_name)

        self.phone = PhoneEdit()
        self.form.addRow("Телефон", self.phone)

        self.email = QLineEdit()
        self.form.addRow("Email", self.email)

        self.birth_date = QDateEdit()
        self.birth_date.setCalendarPopup(True)
        self.birth_date.setDisplayFormat("dd.MM.yyyy")
        self.birth_date.setDate(QDate(1995, 1, 1))
        self.form.addRow("Дата рождения", self.birth_date)

        self.specialization = QLineEdit()
        self.specialization.setPlaceholderText(
            "Йога, функциональный тренинг, тяжёлая атлетика"
        )
        self.form.addRow("Специализация", self.specialization)

        self.experience = QSpinBox()
        self.experience.setRange(0, 60)
        self.experience.setSuffix(" лет")
        self.form.addRow("Стаж", self.experience)

        self.hired_at = QDateEdit()
        self.hired_at.setCalendarPopup(True)
        self.hired_at.setDisplayFormat("dd.MM.yyyy")
        self.hired_at.setDate(QDate.currentDate())
        self.form.addRow("Дата приёма", self.hired_at)

        self.is_head = QCheckBox("Главный тренер секции ТА")
        self.is_head.stateChanged.connect(self._on_head)
        if self.allow_head:
            self.form.addRow("", self.is_head)

        self.payment_type = QComboBox()
        self.payment_type.addItem("За тренировку", "per_session")
        self.payment_type.addItem("Оклад", "salary")
        self.payment_type.currentIndexChanged.connect(self._on_payment)
        self.form.addRow("Оплата труда", self.payment_type)

        self.personal_price = QDoubleSpinBox()
        self.personal_price.setRange(0, 100000)
        self.personal_price.setDecimals(2)
        self.personal_price.setSuffix(" ₽")
        self.personal_price.setValue(1000)
        self.personal_price.valueChanged.connect(self._update_share_hint)
        self.form.addRow("Цена персоналки", self.personal_price)

        self.club_share = QSpinBox()
        self.club_share.setRange(0, 100)
        self.club_share.setValue(40)
        self.club_share.setSuffix(" %")
        self.club_share.valueChanged.connect(self._update_share_hint)
        self.form.addRow("Доля клуба", self.club_share)

        self.share_hint = QLabel("")
        self.share_hint.setProperty("hint", True)
        self.form.addRow("", self.share_hint)

        self.salary = QDoubleSpinBox()
        self.salary.setRange(0, 1000000)
        self.salary.setDecimals(2)
        self.salary.setSuffix(" ₽")
        self.salary.setValue(60000)
        self.form.addRow("Оклад", self.salary)

        self.description = QTextEdit()
        self.description.setMaximumHeight(70)
        self.form.addRow("Описание", self.description)

        root.addLayout(self.form)

        self.note = QLabel("")
        self.note.setProperty("hint", True)
        self.note.setWordWrap(True)
        root.addWidget(self.note)

        box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )
        save = box.button(QDialogButtonBox.StandardButton.Save)
        save.setText("Сохранить" if self.is_edit else "Принять на работу")
        save.setProperty("primary", True)
        box.button(QDialogButtonBox.StandardButton.Cancel).setText("Отмена")
        box.accepted.connect(self._accept)
        box.rejected.connect(self.reject)
        root.addWidget(box)

        self._on_head()
        self._on_payment()

    def _on_head(self):
        head = self.is_head.isChecked()
        if head:
            idx = self.payment_type.findData("salary")
            self.payment_type.setCurrentIndex(idx)
            self.payment_type.setEnabled(False)
            self.note.setText(
                "Главный тренер ведёт только секцию ТА, "
                "не ведёт групповые занятия и не проводит "
                "персональные тренировки."
            )
        else:
            self.payment_type.setEnabled(True)
            self.note.setText("")
        self._on_payment()

    def _on_payment(self):
        per_session = self.payment_type.currentData() == "per_session"
        self.personal_price.setEnabled(per_session)
        self.club_share.setEnabled(per_session)
        self.share_hint.setVisible(per_session)
        self.salary.setEnabled(not per_session)
        self._update_share_hint()

    def _update_share_hint(self):
        if self.payment_type.currentData() != "per_session":
            self.share_hint.setText("")
            return
        share = self.club_share.value()
        price = self.personal_price.value()
        club = price * share / 100
        trainer = price - club
        text = (
            f"С тренировки за {price:,.0f} ₽: "
            f"клубу {club:,.0f} ₽, тренеру {trainer:,.0f} ₽"
        )
        self.share_hint.setText(text.replace(",", " "))

    def _load(self):
        d = self.data
        self.login.setText(d["login"])
        self.login.setEnabled(False)

        self.password.setVisible(False)
        label = self.form.labelForField(self.password)
        if label:
            label.setVisible(False)

        self.last_name.setText(d["last_name"])
        self.first_name.setText(d["first_name"])
        self.middle_name.setText(d["middle_name"] or "")
        self.phone.setText(d["phone"] or "")
        self.email.setText(d["email"] or "")
        if d["birth_date"]:
            self.birth_date.setDate(QDate(d["birth_date"]))

        self.specialization.setText(d["specialization"] or "")
        self.experience.setValue(d["experience_years"] or 0)
        self.description.setPlainText(d["description"] or "")
        if d["hired_at"]:
            self.hired_at.setDate(QDate(d["hired_at"]))

        self.is_head.setChecked(d["is_head"])
        idx = self.payment_type.findData(d["payment_type"])
        self.payment_type.setCurrentIndex(idx)
        if d["personal_price"] is not None:
            self.personal_price.setValue(float(d["personal_price"]))
        if d["salary"] is not None:
            self.salary.setValue(float(d["salary"]))
        self.club_share.setValue(d.get("club_share", 40))
        self._update_share_hint()

    def _accept(self):
        if not self.last_name.text().strip():
            show_error(self, "Проверка", "Укажите фамилию")
            return
        if not self.first_name.text().strip():
            show_error(self, "Проверка", "Укажите имя")
            return
        if not self.phone.is_valid():
            show_error(
                self, "Проверка", "Телефон должен содержать 11 цифр"
            )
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
        self.accept()

    def get_data(self) -> dict:
        return {
            "login": self.login.text(),
            "last_name": self.last_name.text(),
            "first_name": self.first_name.text(),
            "middle_name": self.middle_name.text(),
            "phone": self.phone.text(),
            "email": self.email.text(),
            "birth_date": self.birth_date.date().toPython(),
            "specialization": self.specialization.text(),
            "experience_years": self.experience.value(),
            "description": self.description.toPlainText(),
            "is_head": self.is_head.isChecked(),
            "payment_type": self.payment_type.currentData(),
            "personal_price": Decimal(str(self.personal_price.value())),
            "club_share": self.club_share.value(),
            "salary": Decimal(str(self.salary.value())),
            "hired_at": self.hired_at.date().toPython(),
        }

    def get_password(self) -> str:
        return self.password.text()