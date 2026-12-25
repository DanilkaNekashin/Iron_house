from PySide6.QtWidgets import (
    QFrame, QGridLayout, QLabel, QVBoxLayout, QWidget,
)

from app.services import client as svc
from app.services.auth import CurrentUser
from app.ui.theme import (
    DANGER_BG, DANGER_FG, SUCCESS_BG, SUCCESS_FG, SURFACE_SM,
    TEXT, TEXT_MUTED, WARNING_BG, WARNING_FG,
)
from app.ui.widgets import DataTable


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
        f"color: {TEXT}; font-size: 22px; font-weight: 600;"
        " background: transparent;"
    )
    layout.addWidget(value)
    return card, value


class MembershipPage(QWidget):
    def __init__(self, user: CurrentUser):
        super().__init__()
        self.user = user
        self._build_ui()
        self.reload()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(14)

        title = QLabel("Мой абонемент")
        title.setProperty("h1", True)
        root.addWidget(title)

        self.banner = QLabel("")
        self.banner.setWordWrap(True)
        root.addWidget(self.banner)

        grid = QGridLayout()
        grid.setSpacing(12)
        card1, self.type_value = _metric("Тип абонемента")
        card2, self.until_value = _metric("Действует до")
        card3, self.left_value = _metric("Остаток")
        card4, self.section_value = _metric("Секция ТА")
        for i, c in enumerate([card1, card2, card3, card4]):
            grid.addWidget(c, 0, i)
        root.addLayout(grid)

        self.type_value.setStyleSheet(
            self.type_value.styleSheet().replace("22px", "16px")
        )

        subtitle = QLabel("История абонементов")
        subtitle.setProperty("h2", True)
        root.addWidget(subtitle)

        self.table = DataTable(
            ["Абонемент", "С", "По", "Осталось", "Статус"], stretch_column=0
        )
        root.addWidget(self.table, stretch=1)

    def reload(self):
        info = svc.my_membership(self.user.id)

        if info.has_active:
            self.type_value.setText(info.type_name)
            self.until_value.setText(
                info.end_date.strftime("%d.%m.%Y") if info.end_date
                else "бессрочно"
            )
            if info.visits_left is not None:
                self.left_value.setText(f"{info.visits_left} посещений")
            elif info.days_left is not None:
                self.left_value.setText(f"{info.days_left} дней")
            else:
                self.left_value.setText("—")

            warn = (
                (info.days_left is not None and info.days_left <= 7)
                or (info.visits_left is not None and info.visits_left <= 2)
            )
            if warn:
                self.banner.setText(
                    "Абонемент скоро закончится. Обратитесь к администратору "
                    "для продления."
                )
                self.banner.setStyleSheet(
                    f"background-color: {WARNING_BG}; color: {WARNING_FG};"
                    " border-radius: 6px; padding: 10px 14px;"
                    " font-weight: 600;"
                )
            else:
                self.banner.setText("Абонемент активен. Хорошей тренировки.")
                self.banner.setStyleSheet(
                    f"background-color: {SUCCESS_BG}; color: {SUCCESS_FG};"
                    " border-radius: 6px; padding: 10px 14px;"
                    " font-weight: 600;"
                )
        else:
            self.type_value.setText("—")
            self.until_value.setText("—")
            self.left_value.setText("—")
            self.banner.setText(
                "Действующего абонемента нет. Запись на занятия недоступна. "
                "Обратитесь к администратору."
            )
            self.banner.setStyleSheet(
                f"background-color: {DANGER_BG}; color: {DANGER_FG};"
                " border-radius: 6px; padding: 10px 14px; font-weight: 600;"
            )

        if info.in_section:
            self.section_value.setText(
                f"с {info.section_since:%d.%m.%Y}"
            )
        else:
            self.section_value.setText("—")

        self.table.fill(svc.my_memberships_history(self.user.id))