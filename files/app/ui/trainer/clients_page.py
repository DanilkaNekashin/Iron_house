from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from app.services import trainer as svc
from app.services.auth import CurrentUser
from app.ui.widgets import DataTable


class TrainerClientsPage(QWidget):
    def __init__(self, user: CurrentUser):
        super().__init__()
        self.user = user
        self._build_ui()
        self.reload()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(12)

        title = QLabel("Мои клиенты")
        title.setProperty("h1", True)
        root.addWidget(title)

        hint = QLabel(
            "Клиенты, записанные на ваши групповые занятия "
            "и персональные тренировки."
        )
        hint.setProperty("muted", True)
        root.addWidget(hint)

        self.table = DataTable(
            ["Клиент", "Телефон", "Групповых", "Персональных",
             "Последнее посещение", "Секция ТА"],
            stretch_column=0,
        )
        root.addWidget(self.table, stretch=1)

        self.status = QLabel("")
        self.status.setProperty("hint", True)
        root.addWidget(self.status)

    def reload(self):
        rows = svc.trainer_clients(self.user.trainer_profile_id)
        self.table.fill(
            [
                (
                    r.full_name, r.phone or "—",
                    r.group_count, r.personal_count,
                    r.last_visit.strftime("%d.%m.%Y")
                    if r.last_visit else "—",
                    "Да" if r.in_section else "—",
                )
                for r in rows
            ],
            row_ids=[r.id for r in rows],
        )
        self.status.setText(f"Клиентов: {len(rows)}")