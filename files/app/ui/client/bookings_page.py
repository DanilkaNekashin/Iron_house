from PySide6.QtWidgets import (
    QCheckBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
)

from app.core.constants import CANCEL_GROUP_HOURS
from app.services import client as svc
from app.services.auth import CurrentUser
from app.services.schedule import ENROLL_STATUS
from app.services.users import ServiceError
from app.ui.widgets import DataTable, ask, show_error, show_info


class BookingsPage(QWidget):
    def __init__(self, user: CurrentUser):
        super().__init__()
        self.user = user
        self._build_ui()
        self.reload()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(12)

        title = QLabel("Мои записи")
        title.setProperty("h1", True)
        root.addWidget(title)

        bar = QHBoxLayout()
        self.show_past = QCheckBox("Показывать прошедшие")
        self.show_past.stateChanged.connect(self.reload)
        bar.addWidget(self.show_past)
        bar.addStretch()

        cancel = QPushButton("Отменить запись")
        cancel.clicked.connect(self.on_cancel)
        bar.addWidget(cancel)

        root.addLayout(bar)

        self.table = DataTable(
            ["Дата", "Время", "Занятие", "Тренер", "Статус"],
            stretch_column=2,
        )
        root.addWidget(self.table, stretch=1)

        hint = QLabel(
            f"Отменить запись можно не позднее чем "
            f"за {CANCEL_GROUP_HOURS} ч. до начала занятия."
        )
        hint.setProperty("hint", True)
        root.addWidget(hint)

        self.status = QLabel("")
        self.status.setProperty("hint", True)
        root.addWidget(self.status)

    def reload(self):
        rows = svc.my_enrollments(
            self.user.id, upcoming=not self.show_past.isChecked()
        )
        days = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
        self.table.fill(
            [
                (
                    f"{days[r.start_time.weekday()]}  {r.start_time:%d.%m.%Y}",
                    f"{r.start_time:%H:%M}–{r.end_time:%H:%M}",
                    r.type_name, r.trainer_name,
                    ENROLL_STATUS.get(r.status, r.status),
                )
                for r in rows
            ],
            row_ids=[r.id for r in rows],
        )
        self.status.setText(f"Записей: {len(rows)}")

    def on_cancel(self):
        enrollment_id = self.table.selected_id()
        if enrollment_id is None:
            show_info(self, "Выбор", "Выберите запись")
            return
        reply = ask(self, "Отмена", "Отменить запись на занятие?")
        if not reply:
            return
        try:
            svc.cancel_enrollment(self.user.id, enrollment_id)
        except ServiceError as e:
            show_error(self, "Не получилось", str(e))
            return
        self.reload()