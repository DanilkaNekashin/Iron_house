from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QDateEdit, QGridLayout, QHBoxLayout, QLabel,
    QPushButton, QVBoxLayout, QWidget,
)

from app.services import trainer as svc
from app.services.auth import CurrentUser
from app.ui.metrics import ShareChart, metric
from app.ui.widgets import link_date_range


class TrainerStatsPage(QWidget):
    def __init__(self, user: CurrentUser):
        super().__init__()
        self.user = user
        self._build_ui()
        self.reload()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(14)

        title = QLabel("Статистика")
        title.setProperty("h1", True)
        root.addWidget(title)

        bar = QHBoxLayout()
        bar.addWidget(QLabel("С"))
        self.date_from = QDateEdit()
        self.date_from.setCalendarPopup(True)
        self.date_from.setDisplayFormat("dd.MM.yyyy")
        self.date_from.setDate(QDate.currentDate().addDays(-30))
        self.date_from.dateChanged.connect(self.reload)
        bar.addWidget(self.date_from)

        bar.addWidget(QLabel("по"))
        self.date_to = QDateEdit()
        self.date_to.setCalendarPopup(True)
        self.date_to.setDisplayFormat("dd.MM.yyyy")
        self.date_to.setDate(QDate.currentDate())
        self.date_to.dateChanged.connect(self.reload)
        self._sync_dates = link_date_range(
            self.date_from, self.date_to
        )
        bar.addWidget(self.date_to)

        for label, days in (("Месяц", 30), ("Квартал", 90), ("Год", 365)):
            btn = QPushButton(label)
            btn.clicked.connect(
                lambda _=False, d=days: self._preset(d)
            )
            bar.addWidget(btn)

        bar.addStretch()
        root.addLayout(bar)

        grid = QGridLayout()
        grid.setSpacing(12)

        card1, self.groups_done = metric("Проведено групповых")
        card2, self.groups_planned = metric("Запланировано")
        card3, self.personal_done = metric("Персональных проведено")
        card4, self.attended = metric("Посещений клиентами")
        card5, self.no_shows = metric("Неявок")
        card6, self.income = metric("Доход от персональных тренировок")

        for i, card in enumerate([card1, card2, card3, card4, card5, card6]):
            grid.addWidget(card, i // 3, i % 3)

        root.addLayout(grid)
        charts = QHBoxLayout()
        charts.setSpacing(12)
        self.personal_share = ShareChart("Доля персональных тренировок", True)
        self.attendance = ShareChart("Явка на групповые занятия", True)
        charts.addWidget(self.personal_share)
        charts.addWidget(self.attendance)
        root.addLayout(charts)
        root.addStretch()

    def _preset(self, days: int):
        for widget in (self.date_to, self.date_from):
            widget.blockSignals(True)
        self.date_to.setDate(QDate.currentDate())
        self.date_from.setDate(QDate.currentDate().addDays(-days))
        for widget in (self.date_to, self.date_from):
            widget.blockSignals(False)
        self._sync_dates()
        self.reload()

    def reload(self):
        stats = svc.trainer_stats(
            self.user.trainer_profile_id,
            self.date_from.date().toPython(),
            self.date_to.date().toPython(),
        )
        self.groups_done.setText(str(stats["groups_done"]))
        self.groups_planned.setText(str(stats["groups_planned"]))
        self.personal_done.setText(str(stats["personal_done"]))
        self.attended.setText(str(stats["attended"]))
        self.no_shows.setText(str(stats["no_shows"]))
        self.income.setText(
            f"{stats['personal_payout']:,.0f} ₽".replace(",", " ")
        )
        self.personal_share.set_values(
            stats["personal_done"],
            stats["groups_done"] + stats["personal_done"],
        )
        self.attendance.set_values(
            stats["attended"], stats["attended"] + stats["no_shows"]
        )
