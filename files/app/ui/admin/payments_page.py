from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QComboBox, QDateEdit, QFrame, QHBoxLayout, QLabel, QPushButton,
    QVBoxLayout, QWidget,
)

from app.core.constants import METHOD_LABELS
from app.services import payments as svc
from app.services.auth import CurrentUser
from app.services.users import ServiceError
from app.ui.theme import SURFACE_SM, TEXT, TEXT_MUTED
from app.ui.widgets import (
    DataTable, ask, link_date_range, show_error, show_info,
)


def _metric(label: str) -> tuple[QFrame, QLabel]:
    card = QFrame()
    card.setStyleSheet(
        f"background-color: {SURFACE_SM}; border-radius: 8px;"
    )
    layout = QVBoxLayout(card)
    layout.setContentsMargins(14, 10, 14, 10)
    layout.setSpacing(2)

    title = QLabel(label)
    title.setStyleSheet(
        f"color: {TEXT_MUTED}; font-size: 12px; background: transparent;"
    )
    layout.addWidget(title)

    value = QLabel("—")
    value.setStyleSheet(
        f"color: {TEXT}; font-size: 21px; font-weight: 600;"
        " background: transparent;"
    )
    layout.addWidget(value)
    return card, value


class PaymentsPage(QWidget):
    def __init__(self, user: CurrentUser):
        super().__init__()
        self.user = user
        self._build_ui()
        self.reload()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(12)

        title = QLabel("Оплаты")
        title.setProperty("h1", True)
        root.addWidget(title)

        bar = QHBoxLayout()

        bar.addWidget(QLabel("С"))
        self.date_from = QDateEdit()
        self.date_from.setCalendarPopup(True)
        self.date_from.setDisplayFormat("dd.MM.yyyy")
        self.date_from.setDate(QDate.currentDate().addDays(-30))
        self.date_from.dateChanged.connect(self.reload)
        bar.addWidget(self.date_from)

        bar.addWidget(QLabel("по"))
        self.date_to = QDateEdit()
        self.date_to.setCalendarPopup(True)
        self.date_to.setDisplayFormat("dd.MM.yyyy")
        self.date_to.setDate(QDate.currentDate())
        self.date_to.dateChanged.connect(self.reload)
        link_date_range(self.date_from, self.date_to)
        bar.addWidget(self.date_to)

        self.method = QComboBox()
        self.method.addItem("Все способы", None)
        for code, label in METHOD_LABELS.items():
            self.method.addItem(label, code)
        self.method.currentIndexChanged.connect(self.reload)
        bar.addWidget(self.method)

        bar.addStretch()

        cancel = QPushButton("Отменить оплату")
        cancel.clicked.connect(self.on_cancel)
        bar.addWidget(cancel)

        root.addLayout(bar)

        metrics = QHBoxLayout()
        metrics.setSpacing(10)
        card1, self.total_value = _metric("Сумма за период")
        card2, self.count_value = _metric("Количество оплат")
        card3, self.cash_value = _metric("Наличными")
        card4, self.card_value = _metric("Картой")
        for c in (card1, card2, card3, card4):
            metrics.addWidget(c)
        root.addLayout(metrics)

        self.table = DataTable(
            ["Дата", "Клиент", "Назначение", "Способ", "Сумма", "Принял"],
            stretch_column=2,
        )
        root.addWidget(self.table, stretch=1)

    def reload(self):
        d_from = self.date_from.date().toPython()
        d_to = self.date_to.date().toPython()

        rows = svc.list_payments(d_from, d_to, self.method.currentData())
        self.table.fill(
            [
                (
                    p.payment_date.strftime("%d.%m.%Y %H:%M"),
                    p.client_name, p.target, p.method,
                    f"{p.amount:,.0f} ₽".replace(",", " "),
                    p.accepted_by or "—",
                )
                for p in rows
            ],
            row_ids=[p.id for p in rows],
        )

        stats = svc.payments_total(d_from, d_to)
        fmt = lambda v: f"{v:,.0f} ₽".replace(",", " ")
        self.total_value.setText(fmt(stats["total"]))
        self.count_value.setText(str(stats["count"]))
        self.cash_value.setText(fmt(stats["by_method"].get("cash", 0)))
        self.card_value.setText(fmt(stats["by_method"].get("card", 0)))

    def on_cancel(self):
        payment_id = self.table.selected_id()
        if payment_id is None:
            show_info(self, "Выбор", "Выберите оплату")
            return
        reply = ask(self, "Отмена оплаты",
            "Удалить запись об оплате?\nАбонемент при этом не аннулируется.")
        if not reply:
            return
        try:
            svc.cancel_payment(self.user.id, payment_id)
        except ServiceError as e:
            show_error(self, "Ошибка", str(e))
            return
        self.reload()