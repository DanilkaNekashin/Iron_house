from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDateEdit, QDialog, QDialogButtonBox, QFormLayout,
    QLabel, QLineEdit, QVBoxLayout,
)

from app.core.constants import METHOD_LABELS
from app.services import memberships as svc
from app.ui.widgets import show_error


class SellMembershipDialog(QDialog):
    def __init__(self, parent=None, client_id: int | None = None):
        super().__init__(parent)
        self.setWindowTitle("Продажа абонемента")
        self.setMinimumWidth(430)

        root = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(9)

        self.search = QLineEdit()
        self.search.setPlaceholderText("Фильтр по фамилии")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._reload_clients)
        form.addRow("Поиск", self.search)

        self.client = QComboBox()
        form.addRow("Клиент", self.client)

        self.mtype = QComboBox()
        self.mtype.currentIndexChanged.connect(self._on_type)
        form.addRow("Абонемент", self.mtype)

        self.start = QDateEdit()
        self.start.setCalendarPopup(True)
        self.start.setDisplayFormat("dd.MM.yyyy")
        self.start.setDate(QDate.currentDate())
        form.addRow("Дата начала", self.start)

        self.method = QComboBox()
        for code, label in METHOD_LABELS.items():
            self.method.addItem(label, code)
        form.addRow("Способ оплаты", self.method)

        self.register_payment = QCheckBox("Зарегистрировать оплату")
        self.register_payment.setChecked(True)
        form.addRow("", self.register_payment)

        root.addLayout(form)

        self.summary = QLabel("")
        self.summary.setProperty("muted", True)
        self.summary.setWordWrap(True)
        root.addWidget(self.summary)

        box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )
        ok = box.button(QDialogButtonBox.StandardButton.Ok)
        ok.setText("Продать")
        ok.setProperty("primary", True)
        box.button(QDialogButtonBox.StandardButton.Cancel).setText("Отмена")
        box.accepted.connect(self._accept)
        box.rejected.connect(self.reject)
        root.addWidget(box)

        self._reload_clients()
        self._reload_types()

        if client_id is not None:
            idx = self.client.findData(client_id)
            if idx >= 0:
                self.client.setCurrentIndex(idx)

    def _reload_clients(self):
        current = self.client.currentData()
        self.client.clear()
        for cid, name in svc.list_clients(
            self.search.text(), only_without_membership=True
        ):
            self.client.addItem(name, cid)
        if current is not None:
            idx = self.client.findData(current)
            if idx >= 0:
                self.client.setCurrentIndex(idx)
        self._update_empty_hint()

    def _update_empty_hint(self):
        if self.client.count() == 0:
            self.summary.setText(
                "Нет клиентов без действующего абонемента. "
                "Дождитесь окончания текущего или закройте его "
                "в разделе «Абонементы»."
            )

    def _reload_types(self):
        self.mtype.clear()
        for tid, name, kind, price in svc.active_membership_types():
            self.mtype.addItem(f"{name} — {price:,.0f} ₽".replace(",", " "), tid)
            self.mtype.setItemData(
                self.mtype.count() - 1, (kind, price), Qt.ItemDataRole.UserRole + 1
            )
        self._on_type()

    def _on_type(self):
        data = self.mtype.currentData(Qt.ItemDataRole.UserRole + 1)
        if not data:
            self.summary.setText("")
            return
        kind, price = data
        start = self.start.date().toPython()
        if kind == "unlimited":
            text = f"Безлимитный доступ. Стоимость {price:,.0f} ₽"
        else:
            text = f"Абонемент по посещениям, бессрочный. Стоимость {price:,.0f} ₽"
        self.summary.setText(text.replace(",", " "))

    def _accept(self):
        if self.client.currentData() is None:
            show_error(self, "Проверка", "Выберите клиента")
            return
        if self.mtype.currentData() is None:
            show_error(self, "Проверка", "Выберите тип абонемента")
            return
        self.accept()

    def get_data(self) -> dict:
        return {
            "client_id": self.client.currentData(),
            "type_id": self.mtype.currentData(),
            "start": self.start.date().toPython(),
            "method": self.method.currentData(),
            "register_payment": self.register_payment.isChecked(),
        }