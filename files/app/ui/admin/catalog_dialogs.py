from app.ui.widgets import show_error
from decimal import Decimal

from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox,
    QFormLayout, QLineEdit, QSpinBox, QTextEdit, QVBoxLayout,
)


def _buttons(dialog: QDialog, on_accept) -> QDialogButtonBox:
    box = QDialogButtonBox(
        QDialogButtonBox.StandardButton.Save
        | QDialogButtonBox.StandardButton.Cancel
    )
    save = box.button(QDialogButtonBox.StandardButton.Save)
    save.setText("Сохранить")
    save.setProperty("primary", True)
    box.button(QDialogButtonBox.StandardButton.Cancel).setText("Отмена")
    box.accepted.connect(on_accept)
    box.rejected.connect(dialog.reject)
    return box


class MembershipTypeDialog(QDialog):
    def __init__(self, parent=None, row=None):
        super().__init__(parent)
        self.row = row
        self.setWindowTitle(
            "Тип абонемента" if row else "Новый тип абонемента"
        )
        self.setMinimumWidth(400)

        root = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(9)

        self.name = QLineEdit()
        form.addRow("Название", self.name)

        self.kind = QComboBox()
        self.kind.addItem("Безлимит на срок", "unlimited")
        self.kind.addItem("По количеству посещений", "visits")
        self.kind.currentIndexChanged.connect(self._on_kind)
        form.addRow("Тип", self.kind)

        self.duration = QSpinBox()
        self.duration.setRange(1, 3650)
        self.duration.setValue(30)
        self.duration.setSuffix(" дней")
        form.addRow("Срок действия", self.duration)

        self.visits = QSpinBox()
        self.visits.setRange(1, 500)
        self.visits.setValue(12)
        self.visits.setSuffix(" посещений")
        form.addRow("Количество", self.visits)

        self.price = QDoubleSpinBox()
        self.price.setRange(0, 1000000)
        self.price.setDecimals(2)
        self.price.setSuffix(" ₽")
        self.price.setValue(3000)
        form.addRow("Цена", self.price)

        root.addLayout(form)
        root.addWidget(_buttons(self, self._accept))

        if row:
            self.name.setText(row.name)
            self.kind.setCurrentIndex(self.kind.findData(row.kind))
            if row.duration_days:
                self.duration.setValue(row.duration_days)
            if row.visits_total:
                self.visits.setValue(row.visits_total)
            self.price.setValue(float(row.price))

        self._on_kind()

    def _on_kind(self):
        unlimited = self.kind.currentData() == "unlimited"
        form: QFormLayout = self.layout().itemAt(0).layout()
        self.duration.setVisible(unlimited)
        form.labelForField(self.duration).setVisible(unlimited)
        self.visits.setVisible(not unlimited)
        form.labelForField(self.visits).setVisible(not unlimited)
        self.adjustSize()

    def _accept(self):
        if not self.name.text().strip():
            show_error(self, "Проверка", "Укажите название")
            return
        self.accept()

    def get_data(self) -> dict:
        kind = self.kind.currentData()
        return {
            "name": self.name.text(),
            "kind": kind,
            "duration_days": (
                self.duration.value() if kind == "unlimited" else None
            ),
            "visits_total": (
                self.visits.value() if kind == "visits" else None
            ),
            "price": Decimal(str(self.price.value())),
        }


class HallDialog(QDialog):
    def __init__(self, parent=None, row=None):
        super().__init__(parent)
        self.row = row
        self.setWindowTitle("Зал" if row else "Новый зал")
        self.setMinimumWidth(360)

        root = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(9)

        self.name = QLineEdit()
        form.addRow("Название", self.name)

        self.is_group = QCheckBox("Используется для групповых занятий")
        self.is_group.stateChanged.connect(self._on_group)
        form.addRow("", self.is_group)

        self.capacity = QSpinBox()
        self.capacity.setRange(1, 500)
        self.capacity.setValue(30)
        self.capacity.setSuffix(" чел.")
        form.addRow("Вместимость", self.capacity)

        root.addLayout(form)
        root.addWidget(_buttons(self, self._accept))

        if row:
            self.name.setText(row.name)
            self.is_group.setChecked(row.is_group)
            if row.capacity:
                self.capacity.setValue(row.capacity)

        self._on_group()

    def _on_group(self):
        self.capacity.setEnabled(self.is_group.isChecked())

    def _accept(self):
        if not self.name.text().strip():
            show_error(self, "Проверка", "Укажите название зала")
            return
        self.accept()

    def get_data(self) -> dict:
        return {
            "name": self.name.text(),
            "is_group": self.is_group.isChecked(),
            "capacity": (
                self.capacity.value() if self.is_group.isChecked() else None
            ),
        }


class GroupTypeDialog(QDialog):
    def __init__(self, parent=None, row=None):
        super().__init__(parent)
        self.row = row
        self.setWindowTitle("Вид занятия" if row else "Новый вид занятия")
        self.setMinimumWidth(400)

        root = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(9)

        self.name = QLineEdit()
        form.addRow("Название", self.name)

        self.duration = QSpinBox()
        self.duration.setRange(15, 240)
        self.duration.setSingleStep(5)
        self.duration.setValue(60)
        self.duration.setSuffix(" мин")
        form.addRow("Длительность", self.duration)

        self.description = QTextEdit()
        self.description.setMaximumHeight(80)
        form.addRow("Описание", self.description)

        root.addLayout(form)
        root.addWidget(_buttons(self, self._accept))

        if row:
            self.name.setText(row.name)
            self.duration.setValue(row.duration_minutes)
            self.description.setPlainText(row.description or "")

    def _accept(self):
        if not self.name.text().strip():
            show_error(self, "Проверка", "Укажите название")
            return
        self.accept()

    def get_data(self) -> dict:
        return {
            "name": self.name.text(),
            "duration_minutes": self.duration.value(),
            "description": self.description.toPlainText(),
        }