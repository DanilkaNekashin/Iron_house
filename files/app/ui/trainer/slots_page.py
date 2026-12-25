from datetime import date, timedelta

from PySide6.QtCore import QDate, QTime
from PySide6.QtWidgets import (
    QDateEdit, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QLabel,
    QPushButton, QTimeEdit, QVBoxLayout, QWidget,
)

from app.services import trainer as svc
from app.services.auth import CurrentUser
from app.services.users import ServiceError
from app.ui.widgets import DataTable, show_error, show_info


class CreateSlotsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Открыть слоты")
        self.setMinimumWidth(380)

        root = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(9)

        self.day = QDateEdit()
        self.day.setCalendarPopup(True)
        self.day.setDisplayFormat("dd.MM.yyyy")
        self.day.setDate(QDate.currentDate().addDays(1))
        form.addRow("День", self.day)

        self.time_from = QTimeEdit()
        self.time_from.setDisplayFormat("HH:mm")
        self.time_from.setTime(QTime(10, 0))
        form.addRow("С", self.time_from)

        self.time_to = QTimeEdit()
        self.time_to.setDisplayFormat("HH:mm")
        self.time_to.setTime(QTime(18, 0))
        form.addRow("По", self.time_to)

        self.duration_label = QLabel("2 часа (фиксированная)")
        self.duration_label.setProperty("muted", True)
        form.addRow("Длительность", self.duration_label)

        root.addLayout(form)

        hint = QLabel(
            "Интервал будет нарезан на слоты подряд. "
            "Занятые промежутки пропускаются."
        )
        hint.setProperty("hint", True)
        hint.setWordWrap(True)
        root.addWidget(hint)

        box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )
        ok = box.button(QDialogButtonBox.StandardButton.Ok)
        ok.setText("Открыть")
        ok.setProperty("primary", True)
        box.button(QDialogButtonBox.StandardButton.Cancel).setText("Отмена")
        box.accepted.connect(self.accept)
        box.rejected.connect(self.reject)
        root.addWidget(box)

    def get_data(self) -> dict:
        return {
            "day": self.day.date().toPython(),
            "time_from": self.time_from.time().toPython(),
            "time_to": self.time_to.time().toPython(),
        }

class SlotsPage(QWidget):
    def __init__(self, user: CurrentUser):
        super().__init__()
        self.user = user
        self._offset = 0
        self._build_ui()
        self.reload()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(12)

        title = QLabel("Свободные слоты для персональных тренировок")
        title.setProperty("h1", True)
        root.addWidget(title)

        hint = QLabel(
            "Клиенты видят только незабронированные слоты "
            "и записываются на них самостоятельно."
        )
        hint.setProperty("muted", True)
        root.addWidget(hint)

        bar = QHBoxLayout()
        prev_btn = QPushButton("←")
        prev_btn.setMaximumWidth(44)
        prev_btn.clicked.connect(lambda: self._shift(-1))
        bar.addWidget(prev_btn)

        self.week_label = QLabel("")
        self.week_label.setProperty("h2", True)
        self.week_label.setMinimumWidth(210)
        bar.addWidget(self.week_label)

        next_btn = QPushButton("→")
        next_btn.setMaximumWidth(44)
        next_btn.clicked.connect(lambda: self._shift(1))
        bar.addWidget(next_btn)

        bar.addStretch()

        add = QPushButton("Открыть слоты")
        add.setProperty("primary", True)
        add.clicked.connect(self.on_add)
        bar.addWidget(add)

        remove = QPushButton("Удалить слот")
        remove.clicked.connect(self.on_delete)
        bar.addWidget(remove)

        root.addLayout(bar)

        self.table = DataTable(
            ["Дата", "Время", "Занято", "Клиенты"], stretch_column=3
        )
        root.addWidget(self.table, stretch=1)

        self.status = QLabel("")
        self.status.setProperty("hint", True)
        root.addWidget(self.status)

    def _week_range(self):
        today = date.today()
        monday = today - timedelta(days=today.weekday())
        monday += timedelta(weeks=self._offset)
        return monday, monday + timedelta(days=6)

    def _shift(self, delta):
        self._offset += delta
        self.reload()

    def reload(self):
        start, end = self._week_range()
        self.week_label.setText(f"{start:%d.%m} — {end:%d.%m.%Y}")
        rows = svc.list_slots(self.user.trainer_profile_id, start, end)
        days = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
        self.table.fill(
            [
                (
                    f"{days[r.start_time.weekday()]}  {r.start_time:%d.%m}",
                    f"{r.start_time:%H:%M}–{r.end_time:%H:%M}",
                    f"{r.booked} / {r.capacity}",
                    r.clients,
                )
                for r in rows
            ],
            row_ids=[r.id for r in rows],
        )
        free = sum(1 for r in rows if r.booked < r.capacity)
        self.status.setText(
            f"Всего слотов: {len(rows)}   ·   Со свободными местами: {free}"
        )

    def on_add(self):
        dialog = CreateSlotsDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        d = dialog.get_data()
        try:
            created = svc.create_slots(
                self.user.id, self.user.trainer_profile_id,
                d["day"], d["time_from"], d["time_to"],
            )
        except ServiceError as e:
            show_error(self, "Ошибка", str(e))
            return
        show_info(self, "Готово", f"Открыто слотов: {created}")
        self.reload()

    def on_delete(self):
        slot_id = self.table.selected_id()
        if slot_id is None:
            show_info(self, "Выбор", "Выберите слот")
            return
        try:
            svc.delete_slot(self.user.id, slot_id)
        except ServiceError as e:
            show_error(self, "Ошибка", str(e))
            return
        self.reload()