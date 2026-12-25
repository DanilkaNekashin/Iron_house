from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from app.services import client as svc
from app.services.auth import CurrentUser
from app.ui.widgets import DataTable


class VisitsPage(QWidget):
    def __init__(self, user: CurrentUser):
        super().__init__()
        self.user = user
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(12)

        title = QLabel("История посещений")
        title.setProperty("h1", True)
        root.addWidget(title)

        self.table = DataTable(
            ["Дата", "Время", "По абонементу"], stretch_column=2
        )
        root.addWidget(self.table, stretch=1)

        self.status = QLabel("")
        self.status.setProperty("hint", True)
        root.addWidget(self.status)

        self.reload()

    def reload(self):
        rows = svc.my_visits(self.user.id)
        days = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
        self.table.fill(
            [
                (
                    f"{days[r.date_value.weekday()]}  "
                    f"{r.date_value:%d.%m.%Y}",
                    r.date_value.strftime("%H:%M"),
                    r.label,
                )
                for r in rows
            ],
            row_ids=[r.id for r in rows],
        )
        self.status.setText(f"Всего посещений: {len(rows)}")


class ClientPaymentsPage(QWidget):
    def __init__(self, user: CurrentUser):
        super().__init__()
        self.user = user
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(12)

        title = QLabel("Мои оплаты")
        title.setProperty("h1", True)
        root.addWidget(title)

        self.table = DataTable(
            ["Дата", "Назначение", "Способ", "Сумма"], stretch_column=1
        )
        root.addWidget(self.table, stretch=1)

        self.status = QLabel("")
        self.status.setProperty("hint", True)
        root.addWidget(self.status)

        self.reload()

    def reload(self):
        rows = svc.my_payments(self.user.id)
        total = sum(r[1] for r in rows)
        self.table.fill([
            (
                d.strftime("%d.%m.%Y %H:%M"), target, method,
                f"{amount:,.0f} ₽".replace(",", " "),
            )
            for d, amount, method, target in rows
        ])
        self.status.setText(
            f"Всего оплачено: {total:,.0f} ₽".replace(",", " ")
        )