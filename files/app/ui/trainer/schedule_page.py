from datetime import date, timedelta

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout, QLabel, QPushButton, QSplitter, QVBoxLayout, QWidget,
)

from app.services import schedule as sched_svc
from app.services import trainer as svc
from app.services.auth import CurrentUser
from app.services.users import ServiceError
from app.ui.widgets import DataTable, show_error, show_info


class TrainerSchedulePage(QWidget):
    def __init__(self, user: CurrentUser):
        super().__init__()
        self.user = user
        self._offset = 0
        self._events = []
        self._build_ui()
        self.reload()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(12)

        title = QLabel("Моё расписание")
        title.setProperty("h1", True)
        root.addWidget(title)

        bar = QHBoxLayout()
        prev_btn = QPushButton("←")
        prev_btn.setMaximumWidth(44)
        prev_btn.clicked.connect(lambda: self._shift(-1))
        bar.addWidget(prev_btn)

        self.week_label = QLabel("")
        self.week_label.setProperty("h2", True)
        self.week_label.setMinimumWidth(230)
        self.week_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        bar.addWidget(self.week_label)

        next_btn = QPushButton("→")
        next_btn.setMaximumWidth(44)
        next_btn.clicked.connect(lambda: self._shift(1))
        bar.addWidget(next_btn)

        today = QPushButton("Текущая неделя")
        today.clicked.connect(lambda: self._shift(None))
        bar.addWidget(today)

        bar.addStretch()
        root.addLayout(bar)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 8, 0)
        left_layout.setSpacing(8)

        self.table = DataTable(
            ["Дата", "Время", "Занятие", "Место", "Участники", "Статус"],
            stretch_column=2,
        )
        self.table.itemSelectionChanged.connect(self.reload_people)
        left_layout.addWidget(self.table, stretch=1)

        actions = QHBoxLayout()
        actions.addStretch()

        done = QPushButton("Провести занятие")
        done.setProperty("primary", True)
        done.clicked.connect(self.on_complete)
        actions.addWidget(done)

        left_layout.addLayout(actions)
        splitter.addWidget(left)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(8, 0, 0, 0)
        right_layout.setSpacing(8)

        self.people_title = QLabel("Участники")
        self.people_title.setProperty("h2", True)
        right_layout.addWidget(self.people_title)

        self.people_table = DataTable(
            ["Клиент", "Телефон", "Отметка"], stretch_column=0
        )
        right_layout.addWidget(self.people_table, stretch=1)

        marks = QHBoxLayout()
        marks.addStretch()
        attended = QPushButton("Посетил")
        attended.clicked.connect(lambda: self.on_mark("attended"))
        marks.addWidget(attended)
        no_show = QPushButton("Не явился")
        no_show.clicked.connect(lambda: self.on_mark("no_show"))
        marks.addWidget(no_show)
        right_layout.addLayout(marks)

        splitter.addWidget(right)
        splitter.setSizes([700, 380])
        root.addWidget(splitter, stretch=1)

        self.status = QLabel("")
        self.status.setProperty("hint", True)
        root.addWidget(self.status)

    def _week_range(self):
        today = date.today()
        monday = today - timedelta(days=today.weekday())
        monday += timedelta(weeks=self._offset)
        return monday, monday + timedelta(days=6)

    def _shift(self, delta):
        self._offset = 0 if delta is None else self._offset + delta
        self.reload()

    def reload(self):
        start, end = self._week_range()
        self.week_label.setText(f"{start:%d.%m} — {end:%d.%m.%Y}")
        self._events = svc.trainer_schedule(
            self.user.trainer_profile_id, start, end
        )
        days = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
        labels = {**sched_svc.SESSION_STATUS, **svc.TRAINING_STATUS}
        data = []
        for e in self._events:
            data.append((
                f"{days[e.start_time.weekday()]}  {e.start_time:%d.%m}",
                f"{e.start_time:%H:%M}–{e.end_time:%H:%M}",
                e.title, e.place, e.people,
                labels.get(e.status, e.status),
            ))
        self.table.fill(data, row_ids=[
            (e.id if e.kind == "group" else -e.id) for e in self._events
        ])
        groups = sum(1 for e in self._events if e.kind == "group")
        personal = len(self._events) - groups
        self.status.setText(
            f"Групповых: {groups}   ·   Персональных: {personal}"
        )
        self.reload_people()

    def _selected_event(self):
        raw = self.table.selected_id()
        if raw is None:
            return None
        for e in self._events:
            key = e.id if e.kind == "group" else -e.id
            if key == raw:
                return e
        return None

    def reload_people(self):
        event = self._selected_event()
        if event is None or event.kind != "group":
            self.people_table.fill([])
            self.people_title.setText("Участники")
            return
        rows = sched_svc.session_enrollments(event.id)
        self.people_table.fill(
            [
                (r.client_name, r.phone or "—",
                 sched_svc.ENROLL_STATUS[r.status])
                for r in rows
            ],
            row_ids=[r.id for r in rows],
        )
        self.people_title.setText(f"Участники ({len(rows)})")

    def on_complete(self):
        event = self._selected_event()
        if event is None:
            show_info(self, "Выбор", "Выберите занятие")
            return
        trainer_id = self.user.trainer_profile_id
        try:
            if event.kind == "group":
                svc.complete_session(self.user.id, trainer_id, event.id)
            else:
                # у персонального события id — это id слота
                svc.complete_slot(self.user.id, trainer_id, event.id)
        except ServiceError as e:
            show_error(self, "Ошибка", str(e))
            return
        self.reload()

    def on_mark(self, status: str):
        event = self._selected_event()
        if event is None or event.kind != "group":
            show_info(
                self, "Выбор", "Выберите групповое занятие"
            )
            return
        enrollment_id = self.people_table.selected_id()
        if enrollment_id is None:
            show_info(self, "Выбор", "Выберите участника")
            return
        try:
            svc.mark_enrollment(
                self.user.id, self.user.trainer_profile_id,
                event.id, enrollment_id, status,
            )
        except ServiceError as e:
            show_error(self, "Ошибка", str(e))
            return
        self.reload_people()