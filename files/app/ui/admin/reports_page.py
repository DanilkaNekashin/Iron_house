from decimal import Decimal

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QDateEdit, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLabel,
    QPushButton, QTabWidget, QVBoxLayout, QWidget,
)

from app.core.excel import export_tables
from app.services import reports as svc
from app.services.auth import CurrentUser
from app.ui.theme import SURFACE_SM, TEXT, TEXT_MUTED
from app.ui.widgets import DataTable, link_date_range, show_error, show_info


def money(value) -> str:
    return f"{value:,.0f} ₽".replace(",", " ")


def _metric(label: str):
    card = QFrame()
    card.setStyleSheet(f"background-color: {SURFACE_SM}; border-radius: 8px;")
    layout = QVBoxLayout(card)
    layout.setContentsMargins(14, 10, 14, 10)
    layout.setSpacing(2)

    title = QLabel(label)
    title.setStyleSheet(
        f"color: {TEXT_MUTED}; font-size: 12px; background: transparent;"
    )
    title.setWordWrap(True)
    layout.addWidget(title)

    value = QLabel("—")
    value.setStyleSheet(
        f"color: {TEXT}; font-size: 20px; font-weight: 600;"
        " background: transparent;"
    )
    layout.addWidget(value)
    return card, value


class ReportsPage(QWidget):
    def __init__(self, user: CurrentUser):
        super().__init__()
        self.user = user
        self._build_ui()
        self.reload()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(12)

        title = QLabel("Отчёты")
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

        for label, days in (
            ("Неделя", 7), ("Месяц", 30), ("Квартал", 90), ("Год", 365)
        ):
            btn = QPushButton(label)
            btn.clicked.connect(lambda _=False, d=days: self._preset(d))
            bar.addWidget(btn)

        bar.addStretch()

        export = QPushButton("Выгрузить в Excel")
        export.setProperty("primary", True)
        export.clicked.connect(self.on_export)
        bar.addWidget(export)

        root.addLayout(bar)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._finance_tab(), "Финансы")
        self.tabs.addTab(self._trainers_tab(), "Тренеры")
        self.tabs.addTab(self._groups_tab(), "Занятия")
        self.tabs.addTab(self._visits_tab(), "Посещаемость")
        self.tabs.addTab(self._clients_tab(), "Клиенты")
        root.addWidget(self.tabs, stretch=1)

    def _preset(self, days: int):
        # без блокировки каждый setDate дёргает reload — отчёт считался дважды
        for widget in (self.date_to, self.date_from):
            widget.blockSignals(True)
        self.date_to.setDate(QDate.currentDate())
        self.date_from.setDate(QDate.currentDate().addDays(-days))
        for widget in (self.date_to, self.date_from):
            widget.blockSignals(False)
        self._sync_dates()
        self.reload()

    def _period(self):
        return (
            self.date_from.date().toPython(),
            self.date_to.date().toPython(),
        )

    # ---------- вкладки ----------

    def _finance_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 14, 0, 0)
        layout.setSpacing(12)

        grid = QGridLayout()
        grid.setSpacing(10)
        cards = [
            ("Выручка за период", "total"),
            ("По абонементам", "memberships"),
            ("По персоналкам", "personal"),
            ("Доход клуба", "club"),
            ("К выплате тренерам", "payout"),
        ]
        self.fin_values = {}
        for i, (label, key) in enumerate(cards):
            card, value = _metric(label)
            self.fin_values[key] = value
            grid.addWidget(card, i // 3, i % 3)
        layout.addLayout(grid)

        sub = QLabel("Способы оплаты")
        sub.setProperty("h2", True)
        layout.addWidget(sub)

        self.method_table = DataTable(
            ["Способ", "Сумма", "Операций", "Доля"], stretch_column=0
        )
        self.method_table.setMaximumHeight(170)
        layout.addWidget(self.method_table)

        sub2 = QLabel("Продажи по типам абонементов")
        sub2.setProperty("h2", True)
        layout.addWidget(sub2)

        self.mtype_table = DataTable(
            ["Тип абонемента", "Продано", "Сумма"], stretch_column=0
        )
        layout.addWidget(self.mtype_table, stretch=1)
        return page

    def _trainers_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 14, 0, 0)
        layout.setSpacing(10)

        hint = QLabel(
            "Рейтинг по числу проведённых занятий. "
            "Звездой отмечен главный тренер."
        )
        hint.setProperty("muted", True)
        layout.addWidget(hint)

        self.trainers_table = DataTable(
            ["Тренер", "Групповых", "Персональных", "Всего",
             "Уникальных клиентов", "Выручка", "К выплате"],
            stretch_column=0,
        )
        layout.addWidget(self.trainers_table, stretch=1)
        return page

    def _groups_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 14, 0, 0)
        layout.setSpacing(10)

        hint = QLabel(
            "Популярность направлений по числу записей "
            "и средняя заполняемость групп."
        )
        hint.setProperty("muted", True)
        layout.addWidget(hint)

        self.groups_table = DataTable(
            ["Направление", "Занятий", "Записей", "Посетили",
             "Средняя заполняемость"],
            stretch_column=0,
        )
        layout.addWidget(self.groups_table, stretch=1)
        return page

    def _visits_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 14, 0, 0)
        layout.setSpacing(10)

        row = QHBoxLayout()
        row.setSpacing(14)

        left = QVBoxLayout()
        t1 = QLabel("По дням недели")
        t1.setProperty("h2", True)
        left.addWidget(t1)
        self.weekday_table = DataTable(
            ["День", "Посещений", "Доля"], stretch_column=0
        )
        left.addWidget(self.weekday_table)
        row.addLayout(left)

        right = QVBoxLayout()
        t2 = QLabel("По часам")
        t2.setProperty("h2", True)
        right.addWidget(t2)
        self.hour_table = DataTable(
            ["Час", "Посещений", "Доля"], stretch_column=0
        )
        right.addWidget(self.hour_table)
        row.addLayout(right)

        layout.addLayout(row, stretch=1)

        t3 = QLabel("Динамика по месяцам")
        t3.setProperty("h2", True)
        layout.addWidget(t3)

        self.month_table = DataTable(
            ["Месяц", "Посещений", "Уникальных клиентов"], stretch_column=0
        )
        layout.addWidget(self.month_table, stretch=1)
        return page

    def _clients_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 14, 0, 0)
        layout.setSpacing(12)

        grid = QGridLayout()
        grid.setSpacing(10)
        cards = [
            ("Активных абонементов", "active"),
            ("Истёкших", "expired"),
            ("Израсходованных", "used_up"),
            ("Закрытых досрочно", "closed"),
            ("Клиентов без абонемента", "without"),
        ]
        self.client_values = {}
        for i, (label, key) in enumerate(cards):
            card, value = _metric(label)
            self.client_values[key] = value
            grid.addWidget(card, i // 3, i % 3)
        layout.addLayout(grid)

        sub = QLabel("Самые частые посетители за период")
        sub.setProperty("h2", True)
        layout.addWidget(sub)

        self.top_table = DataTable(
            ["Клиент", "Посещений", "Последний визит"], stretch_column=0
        )
        layout.addWidget(self.top_table, stretch=1)
        return page

    # ---------- данные ----------

    def reload(self):
        d_from, d_to = self._period()
        self.fin = svc.finance_report(d_from, d_to)
        self.fin_values["total"].setText(money(self.fin.total))
        self.fin_values["memberships"].setText(money(self.fin.memberships))
        self.fin_values["personal"].setText(money(self.fin.personal))
        self.fin_values["club"].setText(money(self.fin.club_income))
        self.fin_values["payout"].setText(money(self.fin.trainer_payout))

        total = self.fin.total or Decimal("1")
        self.method_table.fill([
            (name, money(amount), cnt, f"{amount / total * 100:.0f}%")
            for name, amount, cnt in self.fin.by_method
        ])
        self.mtype_table.fill([
            (name, cnt, money(amount))
            for name, cnt, amount in self.fin.by_membership_type
        ])

        self.trainers = svc.trainers_report(d_from, d_to)
        self.trainers_table.fill([
            (
                r.full_name, r.groups_done, r.personal_done,
                r.groups_done + r.personal_done, r.unique_clients,
                money(r.revenue), money(r.payout),
            )
            for r in self.trainers
        ])

        self.groups = svc.group_types_report(d_from, d_to)
        self.groups_table.fill([
            (r.name, r.sessions, r.enrollments, r.attended,
             f"{r.avg_fill}%")
            for r in self.groups
        ])

        self.weekdays = svc.visits_by_weekday(d_from, d_to)
        wd_total = sum(c for _, c in self.weekdays) or 1
        self.weekday_table.fill([
            (name, cnt, f"{cnt / wd_total * 100:.0f}%")
            for name, cnt in self.weekdays
        ])

        self.hours = svc.visits_by_hour(d_from, d_to)
        h_total = sum(c for _, c in self.hours) or 1
        self.hour_table.fill([
            (name, cnt, f"{cnt / h_total * 100:.0f}%")
            for name, cnt in self.hours
        ])

        self.months = svc.visits_by_month(12)
        self.month_table.fill([
            (name, cnt, clients) for name, cnt, clients in self.months
        ])

        self.clients = svc.clients_report(d_from, d_to)
        self.client_values["active"].setText(str(self.clients.active))
        self.client_values["expired"].setText(str(self.clients.expired))
        self.client_values["used_up"].setText(str(self.clients.used_up))
        self.client_values["closed"].setText(str(self.clients.closed))
        self.client_values["without"].setText(
            str(self.clients.without_membership)
        )
        self.top_table.fill([
            (name, cnt, last)
            for name, cnt, last in self.clients.top_visitors
        ])

    # ---------- экспорт ----------

    def on_export(self):
        d_from, d_to = self._period()
        period = f"Период: {d_from:%d.%m.%Y} — {d_to:%d.%m.%Y}"

        default = f"IRON_HOUSE_отчёт_{d_from:%Y%m%d}_{d_to:%Y%m%d}.xlsx"
        path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить отчёт", default, "Excel (*.xlsx)"
        )
        if not path:
            return

        total = self.fin.total or Decimal("1")
        blocks = [
            (
                "Сводка по финансам",
                ["Показатель", "Сумма, ₽"],
                [
                    ("Выручка за период", float(self.fin.total)),
                    ("По абонементам", float(self.fin.memberships)),
                    ("По персональным тренировкам", float(self.fin.personal)),
                    ("Доход клуба", float(self.fin.club_income)),
                    ("К выплате тренерам", float(self.fin.trainer_payout)),
                ],
            ),
            (
                "Способы оплаты",
                ["Способ", "Сумма, ₽", "Операций", "Доля, %"],
                [
                    (name, float(amount), cnt,
                     round(float(amount / total * 100)))
                    for name, amount, cnt in self.fin.by_method
                ],
            ),
            (
                "Продажи по типам абонементов",
                ["Тип абонемента", "Продано", "Сумма, ₽"],
                [
                    (name, cnt, float(amount))
                    for name, cnt, amount in self.fin.by_membership_type
                ],
            ),
            (
                "Тренеры",
                ["Тренер", "Групповых", "Персональных", "Всего",
                 "Уникальных клиентов", "Выручка, ₽", "К выплате, ₽"],
                [
                    (r.full_name, r.groups_done, r.personal_done,
                     r.groups_done + r.personal_done, r.unique_clients,
                     float(r.revenue), float(r.payout))
                    for r in self.trainers
                ],
            ),
            (
                "Направления занятий",
                ["Направление", "Занятий", "Записей", "Посетили",
                 "Заполняемость, %"],
                [
                    (r.name, r.sessions, r.enrollments, r.attended,
                     r.avg_fill)
                    for r in self.groups
                ],
            ),
            (
                "Посещаемость по дням недели",
                ["День", "Посещений"],
                [(name, cnt) for name, cnt in self.weekdays],
            ),
            (
                "Посещаемость по часам",
                ["Час", "Посещений"],
                [(name, cnt) for name, cnt in self.hours],
            ),
            (
                "Динамика по месяцам",
                ["Месяц", "Посещений", "Уникальных клиентов"],
                [
                    (name, cnt, clients)
                    for name, cnt, clients in self.months
                ],
            ),
            (
                "Абонементы",
                ["Статус", "Количество"],
                [
                    ("Активные", self.clients.active),
                    ("Истёкшие", self.clients.expired),
                    ("Израсходованные", self.clients.used_up),
                    ("Закрытые досрочно", self.clients.closed),
                    ("Клиентов без абонемента",
                     self.clients.without_membership),
                ],
            ),
            (
                "Самые частые посетители",
                ["Клиент", "Посещений", "Последний визит"],
                [
                    (name, cnt, last)
                    for name, cnt, last in self.clients.top_visitors
                ],
            ),
        ]

        try:
            saved = export_tables(
                path, "Сводный отчёт по работе зала", period, blocks
            )
        except Exception as e:
            show_error(
                self, "Ошибка",
                f"Не удалось сохранить файл.\n\n{e}",
            )
            return

        show_info(
            self, "Готово", f"Отчёт сохранён:\n{saved}"
        )