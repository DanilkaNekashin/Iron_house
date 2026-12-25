from PySide6.QtWidgets import (
    QComboBox, QDialog, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QVBoxLayout, QWidget, QInputDialog,
)

from app.core.constants import MEMBERSHIP_STATUS_LABELS
from app.services import memberships as svc
from app.services.auth import CurrentUser
from app.services.users import ServiceError
from app.ui.admin.sell_dialog import SellMembershipDialog
from app.ui.widgets import DataTable, ask, show_error, show_info


class MembershipsPage(QWidget):
    def __init__(self, user: CurrentUser):
        super().__init__()
        self.user = user
        self._build_ui()
        self.reload()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(12)

        title = QLabel("Абонементы")
        title.setProperty("h1", True)
        root.addWidget(title)

        bar = QHBoxLayout()

        self.search = QLineEdit()
        self.search.setPlaceholderText("Поиск по фамилии клиента")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.reload)
        bar.addWidget(self.search, stretch=1)

        self.status_filter = QComboBox()
        self.status_filter.addItem("Все статусы", None)
        self.status_filter.addItem("Активные", "active")
        self.status_filter.addItem("Истёкшие", "expired")
        self.status_filter.addItem("Израсходованные", "used_up")
        self.status_filter.addItem("Закрытые досрочно", "closed")
        self.status_filter.currentIndexChanged.connect(self.reload)
        bar.addWidget(self.status_filter)

        sell = QPushButton("Продать абонемент")
        sell.setProperty("primary", True)
        sell.clicked.connect(self.on_sell)
        bar.addWidget(sell)

        root.addLayout(bar)

        self.table = DataTable(
            ["Клиент", "Абонемент", "С", "По", "Осталось", "Цена", "Статус"],
            stretch_column=0,
        )
        root.addWidget(self.table, stretch=1)

        actions = QHBoxLayout()
        self.status = QLabel("")
        self.status.setProperty("hint", True)
        actions.addWidget(self.status)
        actions.addStretch()

        close_btn = QPushButton("Закрыть абонемент")
        close_btn.clicked.connect(self.on_close)
        actions.addWidget(close_btn)

        root.addLayout(actions)

    def reload(self):
        rows = svc.list_memberships(
            search=self.search.text(),
            status=self.status_filter.currentData(),
        )
        data = []
        for r in rows:
            data.append((
                r.client_name, r.type_name,
                r.start_date.strftime("%d.%m.%Y"),
                r.end_date.strftime("%d.%m.%Y") if r.end_date else "—",
                r.visits_left if r.visits_left is not None else "—",
                f"{r.price:,.0f} ₽".replace(",", " "),
                MEMBERSHIP_STATUS_LABELS.get(r.status, r.status),
            ))
        self.table.fill(data, row_ids=[r.id for r in rows])
        active = sum(1 for r in rows if r.status == "active")
        self.status.setText(f"Всего: {len(rows)}   ·   Активных: {active}")

    def on_sell(self):
        dialog = SellMembershipDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        d = dialog.get_data()
        try:
            svc.sell_membership(
                self.user.id, d["client_id"], d["type_id"],
                d["start"], d["method"], d["register_payment"],
            )
        except ServiceError as e:
            show_error(self, "Ошибка", str(e))
            return
        show_info(self, "Готово", "Абонемент оформлен")
        self.reload()

    def on_close(self):
        row_id = self.table.selected_id()
        if row_id is None:
            show_info(self, "Выбор", "Выберите абонемент")
            return

        reason, ok = QInputDialog.getText(
            self, "Досрочное закрытие",
            "Причина закрытия (необязательно):",
        )
        if not ok:
            return

        confirm = ask(self, "Подтверждение",
            "Закрыть абонемент досрочно?\n"
            "Клиент не сможет проходить в зал по нему.")
        if not confirm:
            return

        try:
            svc.close_membership(self.user.id, row_id, reason)
        except ServiceError as e:
            show_error(self, "Ошибка", str(e))
            return
        self.reload()