from PySide6.QtWidgets import (
    QComboBox, QDialog, QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QVBoxLayout, QWidget,
)

from app.services import memberships as svc
from app.services.auth import CurrentUser
from app.services.users import ServiceError
from app.ui.admin.sell_dialog import SellMembershipDialog
from app.ui.theme import (
    DANGER_BG, DANGER_FG, SUCCESS_BG, SUCCESS_FG, SURFACE_SM, TEXT, TEXT_MUTED,
)
from app.ui.widgets import DataTable, ask, show_error, show_info


class CheckInPage(QWidget):
    def __init__(self, user: CurrentUser):
        super().__init__()
        self.user = user
        self._build_ui()
        self._reload_clients()
        self.reload_visits()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(12)

        title = QLabel("Регистрация прихода")
        title.setProperty("h1", True)
        root.addWidget(title)

        bar = QHBoxLayout()

        self.search = QLineEdit()
        self.search.setPlaceholderText("Фильтр по фамилии")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._reload_clients)
        self.search.setMaximumWidth(240)
        bar.addWidget(self.search)

        self.client = QComboBox()
        self.client.setMinimumWidth(280)
        self.client.currentIndexChanged.connect(self.on_check)
        bar.addWidget(self.client, stretch=1)

        check = QPushButton("Проверить")
        check.clicked.connect(self.on_check)
        bar.addWidget(check)

        root.addLayout(bar)

        # --- карточка статуса ---
        self.card = QFrame()
        self.card.setStyleSheet(
            f"background-color: {SURFACE_SM}; border-radius: 8px;"
        )
        card_layout = QVBoxLayout(self.card)
        card_layout.setContentsMargins(18, 14, 18, 14)
        card_layout.setSpacing(6)

        self.card_name = QLabel("Выберите клиента")
        self.card_name.setStyleSheet(
            f"color: {TEXT}; font-size: 17px; font-weight: 600;"
            " background: transparent;"
        )
        card_layout.addWidget(self.card_name)

        self.card_info = QLabel("")
        self.card_info.setStyleSheet(
            f"color: {TEXT_MUTED}; background: transparent;"
        )
        card_layout.addWidget(self.card_info)

        self.card_verdict = QLabel("")
        self.card_verdict.setStyleSheet("background: transparent;")
        card_layout.addWidget(self.card_verdict)

        buttons = QHBoxLayout()
        buttons.addStretch()

        self.sell_btn = QPushButton("Продать абонемент")
        self.sell_btn.clicked.connect(self.on_sell)
        buttons.addWidget(self.sell_btn)

        self.enter_btn = QPushButton("Зарегистрировать приход")
        self.enter_btn.setProperty("primary", True)
        self.enter_btn.setMinimumHeight(38)
        self.enter_btn.clicked.connect(self.on_register)
        buttons.addWidget(self.enter_btn)

        card_layout.addSpacing(4)
        card_layout.addLayout(buttons)

        root.addWidget(self.card)

        subtitle = QLabel("Посещения за сегодня")
        subtitle.setProperty("h2", True)
        root.addWidget(subtitle)

        self.table = DataTable(["Время", "Клиент", "Абонемент"], stretch_column=1)
        root.addWidget(self.table, stretch=1)

        self.status = QLabel("")
        self.status.setProperty("hint", True)
        root.addWidget(self.status)

    def _reload_clients(self):
        self.client.blockSignals(True)
        self.client.clear()
        for cid, name in svc.list_clients(self.search.text()):
            self.client.addItem(name, cid)
        self.client.blockSignals(False)
        self.on_check()

    def on_check(self):
        client_id = self.client.currentData()
        if client_id is None:
            self.card_name.setText("Клиент не выбран")
            self.card_info.setText("")
            self.card_verdict.setText("")
            self.enter_btn.setEnabled(False)
            self.sell_btn.setEnabled(False)
            return

        try:
            info = svc.check_access(client_id)
        except ServiceError as e:
            show_error(self, "Ошибка", str(e))
            return

        self.card_name.setText(info.client_name)

        parts = []
        if info.type_name:
            parts.append(info.type_name)
        if info.end_date:
            parts.append(f"действует до {info.end_date:%d.%m.%Y}")
        if info.visits_left is not None:
            parts.append(f"осталось посещений: {info.visits_left}")
        if info.in_section:
            parts.append("участник секции ТА")
        self.card_info.setText("   ·   ".join(parts) if parts else "—")

        if info.allowed:
            self.card_verdict.setText("Доступ разрешён")
            self.card_verdict.setStyleSheet(
                f"background-color: {SUCCESS_BG}; color: {SUCCESS_FG};"
                " border-radius: 4px; padding: 5px 12px; font-weight: 600;"
            )
        else:
            self.card_verdict.setText(info.reason)
            self.card_verdict.setStyleSheet(
                f"background-color: {DANGER_BG}; color: {DANGER_FG};"
                " border-radius: 4px; padding: 5px 12px; font-weight: 600;"
            )

        self.enter_btn.setEnabled(info.allowed)
        self.sell_btn.setEnabled(not info.allowed)

    def on_register(self):
        client_id = self.client.currentData()
        if client_id is None:
            return

        if svc.visited_today(client_id):
            answer = ask(self, "Повторный приход",
                f"{self.card_name.text()} уже отмечен сегодня.\n"
                "Зарегистрировать приход ещё раз?")
            if not answer:
                return

        try:
            message = svc.register_visit(self.user.id, client_id)
        except ServiceError as e:
            show_error(self, "Отказано", str(e))
            self.on_check()
            return
        self.status.setText(message)
        self.on_check()
        self.reload_visits()

    def on_sell(self):
        client_id = self.client.currentData()
        dialog = SellMembershipDialog(self, client_id=client_id)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        d = dialog.get_data()
        try:
            svc.sell_membership(
                self.user.id, d["client_id"], d["type_id"],
                d["start"], d["method"], d["register_payment"],
            )
        except ServiceError as e:
            show_error(self, "Ошибка", str(e))
            return
        show_info(self, "Готово", "Абонемент оформлен")
        self.on_check()

    def reload_visits(self):
        rows = svc.today_visits()
        self.table.fill(
            [
                (
                    v.visit_datetime.strftime("%H:%M"),
                    v.client_name, v.type_name,
                )
                for v in rows
            ],
            row_ids=[v.id for v in rows],
        )