from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QDateEdit, QFrame, QGridLayout, QHBoxLayout, QLabel,
    QPushButton, QVBoxLayout, QWidget,
)

from app.services import trainer as svc
from app.services.auth import CurrentUser
from app.ui.theme import SURFACE_SM, TEXT, TEXT_MUTED
from app.ui.widgets import link_date_range


def _metric(label: str):
    card = QFrame()
    card.setStyleSheet(f"background-color: {SURFACE_SM}; border-radius: 8px;")
    layout = QVBoxLayout(card)
    layout.setContentsMargins(16, 12, 16, 12)
    layout.setSpacing(2)

    title = QLabel(label)
    title.setStyleSheet(
        f"color: {TEXT_MUTED}; font-size: 12px; background: transparent;"
    )
    layout.addWidget(title)

    value = QLabel("—")
    value.setStyleSheet(
        f"color: {TEXT}; font-size: 24px; font-weight: 600;"
        " background: transparent;"
    )
    layout.addWidget(value)
    return card, value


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

        card1, self.groups_done = _metric("Проведено групповых")
        card2, self.groups_planned = _metric("Запланировано")
        card3, self.personal_done = _metric("Персональных проведено")
        card4, self.attended = _metric("Посещений клиентами")
        card5, self.no_shows = _metric("Неявок")
        card6, self.income = _metric("Заработано на персоналках")

        for i, card in enumerate([card1, card2, card3, card4, card5, card6]):
            grid.addWidget(card, i // 3, i % 3)

        root.addLayout(grid)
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