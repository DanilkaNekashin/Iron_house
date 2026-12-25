from datetime import date, timedelta

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
)

from app.services import client as svc
from app.services.auth import CurrentUser
from app.services.users import ServiceError
from app.ui.widgets import DataTable, show_error, show_info


class ClientSchedulePage(QWidget):
    def __init__(self, user: CurrentUser):
        super().__init__()
        self.user = user
        self._offset = 0
        self._rows = []
        self._build_ui()
        self.reload()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(12)

        title = QLabel("Расписание занятий")
        title.setProperty("h1", True)
        root.addWidget(title)

        bar = QHBoxLayout()
        prev_btn = QPushButton("←")
        prev_btn.setMaximumWidth(44)
        prev_btn.clicked.connect(lambda: self._shift(-1))
        bar.addWidget(prev_btn)

        self.week_label = QLabel("")
        self.week_label.setProperty("h2", True)
        self.week_label.setMinimumWidth(210)
        self.week_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        bar.addWidget(self.week_label)

        next_btn = QPushButton("→")
        next_btn.setMaximumWidth(44)
        next_btn.clicked.connect(lambda: self._shift(1))
        bar.addWidget(next_btn)

        self.only_free = QCheckBox("Только со свободными местами")
        self.only_free.stateChanged.connect(self.reload)
        bar.addWidget(self.only_free)

        bar.addStretch()

        enroll = QPushButton("Записаться")
        enroll.setProperty("primary", True)
        enroll.clicked.connect(self.on_enroll)
        bar.addWidget(enroll)

        root.addLayout(bar)

        self.table = DataTable(
            ["Дата", "Время", "Занятие", "Тренер", "Места", "Я"],
            stretch_column=2,
        )
        self.table.doubleClicked.connect(self.on_enroll)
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
        rows = svc.available_sessions(self.user.id, start, end)

        if self.only_free.isChecked():
            rows = [r for r in rows if r.enrolled < r.capacity]

        self._rows = rows
        days = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
        data = []
        for r in rows:
            free = r.capacity - r.enrolled
            places = f"{free} из {r.capacity}" if free > 0 else "мест нет"
            data.append((
                f"{days[r.start_time.weekday()]}  {r.start_time:%d.%m}",
                f"{r.start_time:%H:%M}–{r.end_time:%H:%M}",
                r.type_name,
                r.trainer_name, places,
                "записан" if r.my_status else "",
            ))
        self.table.fill(data, row_ids=[r.id for r in rows])
        self.status.setText(f"Занятий на неделе: {len(rows)}")

    def on_enroll(self):
        session_id = self.table.selected_id()
        if session_id is None:
            show_info(self, "Выбор", "Выберите занятие")
            return
        try:
            svc.enroll(self.user.id, session_id)
        except ServiceError as e:
            show_error(self, "Не получилось", str(e))
            return
        show_info(self, "Готово", "Вы записаны на занятие")
        self.reload()