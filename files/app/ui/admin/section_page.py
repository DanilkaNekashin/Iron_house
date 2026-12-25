
from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDateEdit, QDialog, QDialogButtonBox, QFormLayout,
    QHBoxLayout, QLabel, QLineEdit, QPushButton, QTextEdit, QVBoxLayout,
    QWidget,
)

from app.services import memberships as mem_svc
from app.services import section as svc
from app.services.auth import CurrentUser
from app.services.users import ServiceError
from app.ui.admin.journal_dialog import JournalDialog
from app.ui.widgets import DataTable, ask, show_error, show_info


class AddMemberDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Приём в секцию")
        self.setMinimumWidth(400)

        root = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(9)

        self.search = QLineEdit()
        self.search.setPlaceholderText("Фильтр по фамилии")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._reload)
        form.addRow("Поиск", self.search)

        self.client = QComboBox()
        form.addRow("Клиент", self.client)

        self.gender = QComboBox()
        self.gender.addItem("Мужской", "male")
        self.gender.addItem("Женский", "female")
        form.addRow("Пол", self.gender)

        self.joined = QDateEdit()
        self.joined.setCalendarPopup(True)
        self.joined.setDisplayFormat("dd.MM.yyyy")
        self.joined.setMaximumDate(QDate.currentDate())
        self.joined.setDate(QDate.currentDate())
        form.addRow("Дата приёма", self.joined)

        self.note = QTextEdit()
        self.note.setMaximumHeight(70)
        self.note.setPlaceholderText("Итоги собеседования, заметки")
        form.addRow("Примечание", self.note)

        root.addLayout(form)

        self.hint = QLabel(
            "Пол определяет доступные весовые категории "
            "и разрядные нормативы."
        )
        self.hint.setProperty("hint", True)
        self.hint.setWordWrap(True)
        root.addWidget(self.hint)

        box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )
        ok = box.button(QDialogButtonBox.StandardButton.Ok)
        ok.setText("Принять")
        ok.setProperty("primary", True)
        box.button(QDialogButtonBox.StandardButton.Cancel).setText("Отмена")
        box.accepted.connect(self.accept)
        box.rejected.connect(self.reject)
        root.addWidget(box)

        self._reload()

    def _reload(self):
        self.client.clear()
        for cid, name in mem_svc.list_clients(
            self.search.text(), only_outside_section=True
        ):
            self.client.addItem(name, cid)
        if self.client.count() == 0:
            self.hint_empty()
        else:
            self.hint.setText(
                "Пол определяет доступные весовые категории "
                "и разрядные нормативы."
            )
    def hint_empty(self):
        self.hint.setText(
            "Все клиенты уже состоят в секции. "
            "Чтобы принять нового, сначала создайте его "
            "в разделе «Пользователи»."
        )

    def get_data(self) -> dict:
        return {
            "client_id": self.client.currentData(),
            "gender": self.gender.currentData(),
            "joined_at": self.joined.date().toPython(),
            "note": self.note.toPlainText(),
        }


class SectionPage(QWidget):
    def __init__(self, user: CurrentUser):
        super().__init__()
        self.user = user
        self._rows = []
        self._build_ui()
        self.reload()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(12)

        title = QLabel("Секция тяжёлой атлетики")
        title.setProperty("h1", True)
        root.addWidget(title)

        hint = QLabel(
            "Приём в секцию — по результатам личного собеседования "
            "с главным тренером. Двойной клик по спортсмену открывает "
            "журнал посещений и результатов."
        )
        hint.setProperty("muted", True)
        hint.setWordWrap(True)
        root.addWidget(hint)

        bar = QHBoxLayout()
        self.show_left = QCheckBox("Показывать выбывших")
        self.show_left.stateChanged.connect(self.reload)
        bar.addWidget(self.show_left)
        bar.addStretch()

        journal = QPushButton("Открыть карточку")
        journal.clicked.connect(self.on_journal)
        bar.addWidget(journal)

        add = QPushButton("Принять в секцию")
        add.setProperty("primary", True)
        add.clicked.connect(self.on_add)
        bar.addWidget(add)

        remove = QPushButton("Исключить")
        remove.clicked.connect(self.on_remove)
        bar.addWidget(remove)

        root.addLayout(bar)

        self.table = DataTable(
            ["Спортсмен", "Кат.", "Рывок", "Толчок", "Сумма", "Разряд",
             "Тренировок", "За месяц", "Посещ.", "Принят"],
            stretch_column=0,
        )
        self.table.doubleClicked.connect(self.on_journal)
        root.addWidget(self.table, stretch=1)

        self.status = QLabel("")
        self.status.setProperty("hint", True)
        root.addWidget(self.status)

    def reload(self):
        self._rows = svc.list_members(
            include_left=self.show_left.isChecked()
        )
        self.table.fill(
            [
                (
                    r.full_name,
                    r.weight_class or "—",
                    r.snatch or "—", r.clean_and_jerk or "—",
                    r.total or "—", r.rank_code or "—",
                    r.total_sessions, r.month_sessions,
                    f"{r.attendance_rate}%",
                    r.joined_at.strftime("%d.%m.%Y"),
                )
                for r in self._rows
            ],
            row_ids=[r.id for r in self._rows],
        )
        active = sum(1 for r in self._rows if r.left_at is None)
        self.status.setText(f"В секции: {active}")

    def _find(self, member_id):
        return next((r for r in self._rows if r.id == member_id), None)

    def on_journal(self):
        member_id = self.table.selected_id()
        if member_id is None:
            show_info(self, "Выбор", "Выберите спортсмена")
            return
        row = self._find(member_id)
        dialog = JournalDialog(
            self, member_id, row.full_name, self.user.id,
            row.gender, row.joined_at,
        )
        dialog.exec()
        self.reload()

    def on_add(self):
        dialog = AddMemberDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        d = dialog.get_data()
        if d["client_id"] is None:
            show_info(
                self, "Выбор", "Нет доступных клиентов"
            )
            return
        try:
            svc.add_member(
                self.user.id, d["client_id"], d["joined_at"],
                d["note"], d["gender"],
            )
        except ServiceError as e:
            show_error(self, "Ошибка", str(e))
            return
        self.reload()

    def on_remove(self):
        member_id = self.table.selected_id()
        if member_id is None:
            show_info(self, "Выбор", "Выберите спортсмена")
            return
        row = self._find(member_id)
        reply = ask(self, "Исключение",
            f"Исключить {row.full_name} из секции?")
        if not reply:
            return
        try:
            svc.remove_member(self.user.id, member_id)
        except ServiceError as e:
            show_error(self, "Ошибка", str(e))
            return
        self.reload()