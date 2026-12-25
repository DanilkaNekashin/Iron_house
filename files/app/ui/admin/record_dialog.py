from datetime import date

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QComboBox, QDateEdit, QDialog, QDialogButtonBox, QFormLayout, QLabel,
    QSpinBox, QTextEdit, QVBoxLayout,
)

from app.services import section as svc
from app.ui.theme import SUCCESS_FG, WARNING_FG


class RecordDialog(QDialog):
    """Внесение результата аттестации."""

    def __init__(self, parent, member_id: int, full_name: str,
                 gender: str, joined_at: date):
        super().__init__(parent)
        self.member_id = member_id
        self.gender = gender
        self.setWindowTitle("Результат аттестации")
        self.setMinimumWidth(420)

        root = QVBoxLayout(self)

        head = QLabel(full_name)
        head.setProperty("h2", True)
        root.addWidget(head)

        form = QFormLayout()
        form.setSpacing(9)

        self.record_date = QDateEdit()
        self.record_date.setCalendarPopup(True)
        self.record_date.setDisplayFormat("dd.MM.yyyy")
        self.record_date.setDate(QDate.currentDate())
        self.record_date.setMinimumDate(QDate(joined_at))
        self.record_date.setMaximumDate(QDate.currentDate())
        form.addRow("Дата", self.record_date)

        self.weight_class = QComboBox()
        for wc in svc.WEIGHT_CLASSES[gender]:
            self.weight_class.addItem(f"{wc} кг", wc)
        self.weight_class.currentIndexChanged.connect(self._recalc)
        form.addRow("Весовая категория", self.weight_class)

        self.snatch = QSpinBox()
        self.snatch.setRange(1, 300)
        self.snatch.setSingleStep(1)
        self.snatch.setValue(80)
        self.snatch.setSuffix(" кг")
        self.snatch.valueChanged.connect(self._recalc)
        form.addRow("Рывок", self.snatch)

        self.jerk = QSpinBox()
        self.jerk.setRange(1, 300)
        self.jerk.setValue(100)
        self.jerk.setSuffix(" кг")
        self.jerk.valueChanged.connect(self._recalc)
        form.addRow("Толчок", self.jerk)

        self.total_label = QLabel("—")
        self.total_label.setProperty("h2", True)
        form.addRow("Сумма двоеборья", self.total_label)

        self.rank_label = QLabel("—")
        form.addRow("Разряд", self.rank_label)

        self.note = QTextEdit()
        self.note.setMaximumHeight(60)
        self.note.setPlaceholderText("Соревнования, прикидка, замечания")
        form.addRow("Примечание", self.note)

        root.addLayout(form)

        hint = QLabel(
            "Разряд определяется автоматически по действующим "
            "разрядным нормативам."
        )
        hint.setProperty("hint", True)
        hint.setWordWrap(True)
        root.addWidget(hint)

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

        self._recalc()

    def _recalc(self):
        total = self.snatch.value() + self.jerk.value()
        self.total_label.setText(f"{total} кг")

        rank = svc.calc_rank(
            self.gender, self.weight_class.currentData(), total
        )
        if rank:
            self.rank_label.setText(rank)
            self.rank_label.setStyleSheet(
                f"color: {SUCCESS_FG}; font-weight: 600; font-size: 15px;"
            )
        else:
            self.rank_label.setText("норматив не выполнен")
            self.rank_label.setStyleSheet(f"color: {WARNING_FG};")

    def get_data(self) -> dict:
        return {
            "record_date": self.record_date.date().toPython(),
            "weight_class": self.weight_class.currentData(),
            "snatch": self.snatch.value(),
            "clean_and_jerk": self.jerk.value(),
            "note": self.note.toPlainText(),
        }