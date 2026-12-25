from PySide6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QFormLayout, QLabel, QSpinBox,
    QVBoxLayout,
)

from app.services import templates as svc
from app.ui.widgets import show_error


class CellDialog(QDialog):
    """Настройка занятия в клетке шаблона."""

    def __init__(self, parent, weekday: int, hour: int,
                 group_type_id: int | None = None, cell=None):
        super().__init__(parent)
        self.setWindowTitle("Занятие в расписании")
        self.setMinimumWidth(380)
        self.weekday = weekday
        self.hour = hour

        root = QVBoxLayout(self)

        head = QLabel(
            f"{svc.WEEKDAYS[weekday]}, {hour:02d}:00"
        )
        head.setProperty("h2", True)
        root.addWidget(head)

        form = QFormLayout()
        form.setSpacing(9)

        self.gtype = QComboBox()
        self._durations = {}
        for gid, name, minutes in svc.group_types_for_blocks():
            self.gtype.addItem(f"{name} ({minutes} мин)", gid)
            self._durations[gid] = minutes
        self.gtype.currentIndexChanged.connect(self._update_info)
        form.addRow("Занятие", self.gtype)

        self.trainer = QComboBox()
        for tid, name in svc.group_trainers():
            self.trainer.addItem(name, tid)
        form.addRow("Тренер", self.trainer)

        hall = svc.default_group_hall()
        self.hall_id = hall[0] if hall else None
        self.hall_capacity = hall[2] if hall else 30
        hall_label = QLabel(hall[1] if hall else "зал не найден")
        hall_label.setProperty("muted", True)
        form.addRow("Зал", hall_label)

        self.capacity = QSpinBox()
        self.capacity.setRange(1, self.hall_capacity)
        self.capacity.setValue(self.hall_capacity)
        self.capacity.setSuffix(" мест")
        form.addRow("Мест", self.capacity)

        root.addLayout(form)

        self.info = QLabel("")
        self.info.setProperty("hint", True)
        root.addWidget(self.info)

        box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )
        save = box.button(QDialogButtonBox.StandardButton.Save)
        save.setText("Поставить")
        save.setProperty("primary", True)
        box.button(QDialogButtonBox.StandardButton.Cancel).setText("Отмена")
        box.accepted.connect(self._accept)
        box.rejected.connect(self.reject)
        root.addWidget(box)

        if cell is not None:
            idx = self.gtype.findData(cell.group_type_id)
            if idx >= 0:
                self.gtype.setCurrentIndex(idx)
            idx = self.trainer.findData(cell.trainer_id)
            if idx >= 0:
                self.trainer.setCurrentIndex(idx)
            self.capacity.setValue(cell.capacity)
            save.setText("Сохранить")
        elif group_type_id is not None:
            idx = self.gtype.findData(group_type_id)
            if idx >= 0:
                self.gtype.setCurrentIndex(idx)

        self._update_info()

    def _update_info(self):
        minutes = self._durations.get(self.gtype.currentData(), 60)
        end_hour = self.hour + minutes // 60
        end_min = minutes % 60
        self.info.setText(
            f"Занятие займёт {minutes} мин: "
            f"{self.hour:02d}:00 – {end_hour:02d}:{end_min:02d}"
        )

    def _accept(self):
        if self.gtype.currentData() is None:
            show_error(self, "Проверка", "Выберите вид занятия")
            return
        if self.trainer.currentData() is None:
            show_error(
                self, "Проверка",
                "Нет доступных тренеров. Наймите тренера в разделе «Тренеры»",
            )
            return
        if self.hall_id is None:
            show_error(
                self, "Проверка",
                "Не найден групповой зал. Создайте его в справочниках",
            )
            return
        self.accept()

    def get_cell(self):
        gid = self.gtype.currentData()
        from datetime import time
        return svc.TemplateCell(
            weekday=self.weekday,
            start_time=time(self.hour, 0),
            group_type_id=gid,
            type_name=self.gtype.currentText().split(" (")[0],
            duration=self._durations[gid],
            trainer_id=self.trainer.currentData(),
            trainer_name=self.trainer.currentText(),
            hall_id=self.hall_id,
            hall_name="",
            capacity=self.capacity.value(),
        )