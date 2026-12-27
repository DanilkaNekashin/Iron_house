from decimal import Decimal

from PySide6.QtCore import QDate, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QDateEdit, QFileDialog, QGridLayout, QHBoxLayout, QLabel, QMenu,
    QPushButton, QStackedWidget, QTabWidget, QVBoxLayout, QWidget,
)

from app.services import report_data as forms
from app.ui.report_pdf import save_report
from app.services import reports as svc
from app.services.auth import CurrentUser
from app.ui.metrics import MonthlyChart, ShareChart, metric
from app.ui.widgets import DataTable, link_date_range, ask, show_error


def money(value) -> str:
    return f"{value:,.0f} ₽".replace(",", " ")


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

        export = QPushButton("Сформировать отчёт")
        export.setProperty("primary", True)
        menu = QMenu(export)
        menu.addAction("Текущая вкладка (PDF)", lambda: self.on_export())
        menu.addAction("Все разделы (PDF)", lambda: self.on_export(True))
        export.setMenu(menu)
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
            ("За персональные тренировки", "personal"),
            ("Доход клуба", "club"),
            ("К выплате тренерам", "payout"),
        ]
        self.fin_values = {}
        for i, (label, key) in enumerate(cards):
            card, value = metric(label)
            self.fin_values[key] = value
            grid.addWidget(card, i // 3, i % 3)
        self.fin_share = ShareChart("Доля абонементов")
        grid.addWidget(self.fin_share, 1, 2)
        layout.addLayout(grid)

        sub = QLabel("Способы оплаты")
        sub.setProperty("h2", True)
        layout.addWidget(sub)

        self.method_table = DataTable(
            ["Способ", "Сумма", "Операций", "Доля"], stretch_column=0
        )
        self.method_table.setMaximumHeight(132)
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

        controls = QHBoxLayout()
        t3 = QLabel("Посещения за последние 12 месяцев")
        t3.setProperty("h2", True)
        controls.addWidget(t3)
        controls.addStretch()
        switch = QPushButton("Показать таблицу")
        switch.setObjectName("chartMode")
        switch.setCheckable(True)
        controls.addWidget(switch)
        layout.addLayout(controls)
        views = QStackedWidget()
        self.month_chart = MonthlyChart()
        views.addWidget(self.month_chart)

        self.month_table = DataTable(
            ["Месяц", "Посещений", "Уникальных клиентов"], stretch_column=0
        )
        views.addWidget(self.month_table)
        layout.addWidget(views, stretch=1)

        def change_view(table):
            views.setCurrentIndex(int(table))
            switch.setText("Показать график" if table else "Показать таблицу")

        switch.toggled.connect(change_view)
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
            card, value = metric(label)
            self.client_values[key] = value
            grid.addWidget(card, i // 3, i % 3)
        self.active_share = ShareChart("С абонементом")
        grid.addWidget(self.active_share, 1, 2)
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
        self.fin_share.set_values(self.fin.memberships, self.fin.total)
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
        self.month_chart.set_rows(self.months)
        self.month_table.fill([
            (name, cnt, clients) for name, cnt, clients in self.months
        ])

        self.clients = svc.clients_report(d_from, d_to)
        self.active_share.set_values(
            self.clients.active,
            self.clients.active + self.clients.without_membership,
        )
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

    def on_export(self, all_tabs=False):
        start, end = self._period()
        index = self.tabs.currentIndex()
        name = "Сводный" if all_tabs else self.tabs.tabText(index)
        default = f"IRON_HOUSE_{name}_{start:%Y%m%d}_{end:%Y%m%d}.pdf"
        path, _ = QFileDialog.getSaveFileName(
            self, "Сформировать отчёт", default, "Документ PDF (*.pdf)"
        )
        if not path:
            return

        try:
            builders = [
                lambda: forms.finance(self.fin),
                lambda: forms.trainers(self.trainers),
                lambda: forms.groups(self.groups),
                lambda: forms.visits(self.weekdays, self.hours, self.months),
                lambda: forms.clients(self.clients),
            ]
            reports = ([build() for build in builders] if all_tabs
                       else [builders[index]()])
            saved = save_report(
                path, reports, (start, end), self.user.full_name
            )
        except Exception as error:
            show_error(self, "Ошибка", f"Не удалось создать PDF.\n\n{error}")
            return
        if ask(self, "Отчёт сформирован",
               f"Файл сохранён в {saved}\n\nОткрыть PDF?", default_yes=True):
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(saved))):
                show_error(self, "Не удалось открыть PDF",
                           f"Откройте файл вручную.\n{saved}")
