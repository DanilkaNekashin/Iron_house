from datetime import date, timedelta

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout, QLabel, QPushButton, QSplitter, QVBoxLayout, QWidget,
)

from app.core.constants import CANCEL_PERSONAL_HOURS
from app.services import client as svc
from app.services.auth import CurrentUser
from app.services.trainer import TRAINING_STATUS
from app.services.users import ServiceError
from app.ui.widgets import DataTable, show_error, show_info


class PersonalPage(QWidget):
    def __init__(self, user: CurrentUser):
        super().__init__()
        self.user = user
        self._build_ui()
        self.reload()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(12)

        title = QLabel("Персональные тренировки")
        title.setProperty("h1", True)
        root.addWidget(title)

        splitter = QSplitter(Qt.Orientation.Vertical)

        top = QWidget()
        top_layout = QVBoxLayout(top)
        top_layout.setContentsMargins(0, 0, 0, 8)
        top_layout.setSpacing(8)

        free_title = QLabel("Свободное время тренеров на две недели")
        free_title.setProperty("h2", True)
        top_layout.addWidget(free_title)

        self.free_table = DataTable(
            ["Дата", "Время", "Тренер", "Специализация", "Мест", "Цена"],
            stretch_column=3,
        )
        self.free_table.doubleClicked.connect(self.on_book)
        top_layout.addWidget(self.free_table, stretch=1)

        book_bar = QHBoxLayout()
        book_bar.addStretch()
        book = QPushButton("Записаться")
        book.setProperty("primary", True)
        book.clicked.connect(self.on_book)
        book_bar.addWidget(book)
        top_layout.addLayout(book_bar)

        splitter.addWidget(top)

        bottom = QWidget()
        bottom_layout = QVBoxLayout(bottom)
        bottom_layout.setContentsMargins(0, 8, 0, 0)
        bottom_layout.setSpacing(8)

        my_title = QLabel("Мои тренировки")
        my_title.setProperty("h2", True)
        bottom_layout.addWidget(my_title)

        self.my_table = DataTable(
            ["Дата", "Время", "Тренер", "Стоимость", "Статус"],
            stretch_column=2,
        )
        bottom_layout.addWidget(self.my_table, stretch=1)

        cancel_bar = QHBoxLayout()
        hint = QLabel(
            f"Отмена возможна не позднее чем "
            f"за {CANCEL_PERSONAL_HOURS} ч. до начала."
        )
        hint.setProperty("hint", True)
        cancel_bar.addWidget(hint)
        cancel_bar.addStretch()
        cancel = QPushButton("Отменить")
        cancel.clicked.connect(self.on_cancel)
        cancel_bar.addWidget(cancel)
        bottom_layout.addLayout(cancel_bar)

        splitter.addWidget(bottom)
        splitter.setSizes([340, 300])
        root.addWidget(splitter, stretch=1)

    def reload(self):
        today = date.today()
        slots = svc.free_slots(today, today + timedelta(days=14))
        days = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
        self.free_table.fill(
            [
                (
                    f"{days[s.start_time.weekday()]}  {s.start_time:%d.%m}",
                    f"{s.start_time:%H:%M}–{s.end_time:%H:%M}",
                    s.trainer_name, s.specialization or "—",
                    f"{s.free_places} из {s.capacity}",
                    f"{s.price:,.0f} ₽".replace(",", " "),
                )
                for s in slots
            ],
            row_ids=[s.id for s in slots],
        )

        trainings = svc.my_trainings(self.user.id)
        self.my_table.fill(
            [
                (
                    t.start_time.strftime("%d.%m.%Y"),
                    f"{t.start_time:%H:%M}–{t.end_time:%H:%M}",
                    t.trainer_name,
                    f"{t.price:,.0f} ₽".replace(",", " "),
                    TRAINING_STATUS.get(t.status, t.status),
                )
                for t in trainings
            ],
            row_ids=[t.id for t in trainings],
        )

    def on_book(self):
        slot_id = self.free_table.selected_id()
        if slot_id is None:
            show_info(self, "Выбор", "Выберите время")
            return
        try:
            svc.book_slot(self.user.id, slot_id)
        except ServiceError as e:
            show_error(self, "Не получилось", str(e))
            return
        show_info(
            self, "Готово",
            "Вы записаны. Оплата производится на стойке администратора."
        )
        self.reload()

    def on_cancel(self):
        training_id = self.my_table.selected_id()
        if training_id is None:
            show_info(self, "Выбор", "Выберите тренировку")
            return
        try:
            svc.cancel_training(self.user.id, training_id)
        except ServiceError as e:
            show_error(self, "Не получилось", str(e))
            return
        self.reload()