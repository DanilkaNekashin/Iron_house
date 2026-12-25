from datetime import timedelta

from PySide6.QtCore import QDate, QDateTime, QTime
from PySide6.QtWidgets import (
    QComboBox, QDateTimeEdit, QDialog, QDialogButtonBox, QFormLayout, QLabel,
    QSpinBox, QVBoxLayout,
)

from app.services import schedule as svc


class SessionDialog(QDialog):
    def __init__(self, parent=None, row=None, default_date=None):
        super().__init__(parent)
        self.row = row
        self.setWindowTitle("Занятие" if row else "Новое занятие")
        self.setMinimumWidth(420)

        root = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(9)

        self.gtype = QComboBox()
        self._durations = {}
        for gid, name, minutes in svc.group_types_list():
            self.gtype.addItem(name, gid)
            self._durations[gid] = minutes
        self.gtype.currentIndexChanged.connect(self._update_end)
        form.addRow("Вид занятия", self.gtype)

        self.trainer = QComboBox()
        for tid, name in svc.trainers_list():
            self.trainer.addItem(name, tid)
        form.addRow("Тренер", self.trainer)

        self.hall = QComboBox()
        self._capacities = {}
        for hid, name, cap in svc.group_halls_list():
            self.hall.addItem(name, hid)
            self._capacities[hid] = cap
        self.hall.currentIndexChanged.connect(self._on_hall)
        form.addRow("Зал", self.hall)

        self.start = QDateTimeEdit()
        self.start.setCalendarPopup(True)
        self.start.setDisplayFormat("dd.MM.yyyy  HH:mm")
        base = default_date or QDate.currentDate()
        self.start.setDateTime(QDateTime(base, QTime(10, 0)))
        self.start.dateTimeChanged.connect(self._update_end)
        form.addRow("Начало", self.start)

        self.capacity = QSpinBox()
        self.capacity.setRange(1, 500)
        self.capacity.setSuffix(" мест")
        form.addRow("Мест", self.capacity)

        root.addLayout(form)

        self.info = QLabel("")
        self.info.setProperty("muted", True)
        root.addWidget(self.info)

        box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )
        save = box.button(QDialogButtonBox.StandardButton.Save)
        save.setText("Сохранить")
        save.setProperty("primary", True)
        box.button(QDialogButtonBox.StandardButton.Cancel).setText("Отмена")
        box.accepted.connect(self.accept)
        box.rejected.connect(self.reject)
        root.addWidget(box)

        if row:
            self.gtype.setCurrentIndex(
                max(0, self.gtype.findText(row.type_name))
            )
            self.trainer.setCurrentIndex(
                max(0, self.trainer.findText(row.trainer_name))
            )
            self.hall.setCurrentIndex(
                max(0, self.hall.findText(row.hall_name))
            )
            self.start.setDateTime(QDateTime(row.start_time))
            self.capacity.setValue(row.capacity)
        else:
            self._on_hall()

        self._update_end()

    def _on_hall(self):
        cap = self._capacities.get(self.hall.currentData())
        if cap:
            self.capacity.setMaximum(cap)
            self.capacity.setValue(cap)

    def _update_end(self):
        minutes = self._durations.get(self.gtype.currentData(), 60)
        start = self.start.dateTime().toPython()
        end = start + timedelta(minutes=minutes)
        self.info.setText(
            f"Длительность {minutes} мин, окончание в {end:%H:%M}"
        )

    def get_data(self) -> dict:
        return {
            "group_type_id": self.gtype.currentData(),
            "trainer_id": self.trainer.currentData(),
            "hall_id": self.hall.currentData(),
            "start_time": self.start.dateTime().toPython(),
            "capacity": self.capacity.value(),
        }