from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QComboBox, QDateEdit, QHBoxLayout, QLabel, QPushButton,
    QVBoxLayout, QWidget,
)

from app.services import payments as svc
from app.services.auth import CurrentUser
from app.ui.widgets import DataTable, link_date_range


class AuditPage(QWidget):
    def __init__(self, user: CurrentUser):
        super().__init__()
        self.user = user
        self._build_ui()
        self.reload()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(12)

        title = QLabel("Журнал действий")
        title.setProperty("h1", True)
        root.addWidget(title)

        bar = QHBoxLayout()

        bar.addWidget(QLabel("С"))
        self.date_from = QDateEdit()
        self.date_from.setCalendarPopup(True)
        self.date_from.setDisplayFormat("dd.MM.yyyy")
        self.date_from.setDate(QDate.currentDate().addDays(-7))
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

        self.action = QComboBox()
        self.action.addItem("Все действия", None)
        self.action.addItem("Создание", "create")
        self.action.addItem("Изменение", "update")
        self.action.addItem("Удаление", "delete")
        self.action.currentIndexChanged.connect(self.reload)
        bar.addWidget(self.action)

        bar.addStretch()

        refresh = QPushButton("Обновить")
        refresh.clicked.connect(self.reload)
        bar.addWidget(refresh)

        root.addLayout(bar)

        self.table = DataTable(
            ["Дата и время", "Пользователь", "Действие", "Таблица", "Описание"],
            stretch_column=4,
        )
        root.addWidget(self.table, stretch=1)

        self.status = QLabel("")
        self.status.setProperty("hint", True)
        root.addWidget(self.status)

    def reload(self):
        rows = svc.list_audit(
            self.date_from.date().toPython(),
            self.date_to.date().toPython(),
            self.action.currentData(),
        )
        self.table.fill(
            [
                (
                    a.created_at.strftime("%d.%m.%Y %H:%M:%S"),
                    a.user_name or "—", a.action,
                    a.table_name or "—", a.details or "—",
                )
                for a in rows
            ],
            row_ids=[a.id for a in rows],
        )
        self.status.setText(f"Записей: {len(rows)}")