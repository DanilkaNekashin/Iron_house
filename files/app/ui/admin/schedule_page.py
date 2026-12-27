from datetime import date, timedelta

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QComboBox, QDialog, QHBoxLayout, QLabel, QPushButton, QSplitter,
    QVBoxLayout, QWidget,
)
from PySide6.QtCore import Qt

from app.services import schedule as svc
from app.services.auth import CurrentUser
from app.services.users import ServiceError
from app.ui.admin.session_dialog import SessionDialog
from app.ui.widgets import DataTable, ask, show_error, show_info


class SchedulePage(QWidget):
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

        title = QLabel("Расписание групповых занятий")
        title.setProperty("h1", True)
        root.addWidget(title)

        bar = QHBoxLayout()

        prev_btn = QPushButton("←")
        prev_btn.setMaximumWidth(44)
        prev_btn.clicked.connect(lambda: self._shift(-1))
        bar.addWidget(prev_btn)

        self.week_label = QLabel("")
        self.week_label.setProperty("h2", True)
        self.week_label.setMinimumWidth(172)
        self.week_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        bar.addWidget(self.week_label)

        next_btn = QPushButton("→")
        next_btn.setMaximumWidth(44)
        next_btn.clicked.connect(lambda: self._shift(1))
        bar.addWidget(next_btn)

        today_btn = QPushButton("Текущая неделя")
        today_btn.clicked.connect(lambda: self._shift(None))
        bar.addWidget(today_btn)

        bar.addStretch()

        self.trainer_filter = QComboBox()
        self.trainer_filter.addItem("Все тренеры", None)
        for tid, name in svc.trainers_list():
            self.trainer_filter.addItem(name, tid)
        self.trainer_filter.currentIndexChanged.connect(self.reload)
        bar.addWidget(self.trainer_filter)

        add = QPushButton("Добавить занятие")
        add.setProperty("primary", True)
        add.clicked.connect(self.on_add)
        bar.addWidget(add)

        root.addLayout(bar)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 8, 0)
        left_layout.setSpacing(8)

        self.table = DataTable(
            ["Дата", "Время", "Занятие", "Тренер", "Зал", "Записано", "Статус"],
            stretch_column=2,
        )
        self.table.itemSelectionChanged.connect(self.reload_enrollments)
        self.table.doubleClicked.connect(self.on_edit)
        left_layout.addWidget(self.table, stretch=1)

        actions = QHBoxLayout()
        actions.addStretch()
        for text, handler in (
            ("Изменить", self.on_edit),
            ("Провести", lambda: self.on_status("done")),
            ("Отменить", lambda: self.on_status("cancelled")),
            ("Удалить", self.on_delete),
        ):
            btn = QPushButton(text)
            btn.clicked.connect(handler)
            actions.addWidget(btn)
        left_layout.addLayout(actions)

        splitter.addWidget(left)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(8, 0, 0, 0)
        right_layout.setSpacing(8)

        self.enroll_title = QLabel("Записанные клиенты")
        self.enroll_title.setProperty("h2", True)
        right_layout.addWidget(self.enroll_title)

        self.enroll_table = DataTable(
            ["Клиент", "Телефон", "Статус"], stretch_column=0
        )
        self.enroll_table.empty_text = "Выберите занятие"
        right_layout.addWidget(self.enroll_table, stretch=1)

        mark = QHBoxLayout()
        mark.addStretch()
        attended = QPushButton("Посетил")
        attended.clicked.connect(lambda: self.on_mark("attended"))
        mark.addWidget(attended)
        no_show = QPushButton("Не явился")
        no_show.clicked.connect(lambda: self.on_mark("no_show"))
        mark.addWidget(no_show)
        right_layout.addLayout(mark)

        splitter.addWidget(right)
        splitter.setSizes([720, 380])
        root.addWidget(splitter, stretch=1)

        self.status = QLabel("")
        self.status.setProperty("hint", True)
        root.addWidget(self.status)

    def _week_range(self) -> tuple[date, date]:
        today = date.today()
        monday = today - timedelta(days=today.weekday())
        monday += timedelta(weeks=self._offset)
        return monday, monday + timedelta(days=6)

    def _shift(self, delta):
        self._offset = 0 if delta is None else self._offset + delta
        self.reload()

    def reload(self):
        start, end = self._week_range()
        self.week_label.setText(
            f"{start:%d.%m} — {end:%d.%m.%Y}"
        )
        self._rows = svc.list_sessions(
            start, end, self.trainer_filter.currentData()
        )
        days = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
        data = []
        for r in self._rows:
            data.append((
                f"{days[r.start_time.weekday()]}  {r.start_time:%d.%m}",
                f"{r.start_time:%H:%M}–{r.end_time:%H:%M}",
                r.type_name,
                r.trainer_name, r.hall_name,
                f"{r.enrolled} / {r.capacity}",
                svc.SESSION_STATUS[r.status],
            ))
        self.table.fill(data, row_ids=[r.id for r in self._rows])
        self.status.setText(f"Занятий на неделе: {len(self._rows)}")
        self.reload_enrollments()

    def reload_enrollments(self):
        session_id = self.table.selected_id()
        if session_id is None:
            self.enroll_table.empty_text = "Выберите занятие"
            self.enroll_table.fill([])
            self.enroll_title.setText("Записанные клиенты")
            return
        self.enroll_table.empty_text = "Записей пока нет"
        rows = svc.session_enrollments(session_id)
        self.enroll_table.fill(
            [
                (e.client_name, e.phone or "—", svc.ENROLL_STATUS[e.status])
                for e in rows
            ],
            row_ids=[e.id for e in rows],
        )
        self.enroll_title.setText(f"Записанные клиенты ({len(rows)})")

    def _selected(self):
        session_id = self.table.selected_id()
        if session_id is None:
            show_info(self, "Выбор", "Выберите занятие")
        return session_id

    def _find(self, session_id):
        return next((r for r in self._rows if r.id == session_id), None)

    def on_add(self):
        start, _ = self._week_range()
        dialog = SessionDialog(self, default_date=QDate(start))
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            svc.save_session(self.user.id, dialog.get_data(), None)
        except ServiceError as e:
            show_error(self, "Ошибка", str(e))
            return
        self.reload()

    def on_edit(self):
        session_id = self._selected()
        if session_id is None:
            return
        dialog = SessionDialog(self, row=self._find(session_id))
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            svc.save_session(self.user.id, dialog.get_data(), session_id)
        except ServiceError as e:
            show_error(self, "Ошибка", str(e))
            return
        self.reload()

    def on_status(self, status: str):
        session_id = self._selected()
        if session_id is None:
            return
        if status == "cancelled":
            reply = ask(self, "Отмена занятия",
                "Отменить занятие? Все записи клиентов будут отменены.")
            if not reply:
                return
        try:
            svc.set_session_status(self.user.id, session_id, status)
        except ServiceError as e:
            show_error(self, "Ошибка", str(e))
            return
        self.reload()

    def on_delete(self):
        session_id = self._selected()
        if session_id is None:
            return
        reply = ask(self, "Удаление", "Удалить занятие из расписания?")
        if not reply:
            return
        try:
            svc.delete_session(self.user.id, session_id)
        except ServiceError as e:
            show_error(self, "Ошибка", str(e))
            return
        self.reload()

    def on_mark(self, status: str):
        enrollment_id = self.enroll_table.selected_id()
        if enrollment_id is None:
            show_info(self, "Выбор", "Выберите клиента")
            return
        try:
            svc.set_enrollment_status(self.user.id, enrollment_id, status)
        except ServiceError as e:
            show_error(self, "Ошибка", str(e))
            return
        self.reload_enrollments()