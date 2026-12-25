from PySide6.QtWidgets import (
    QHBoxLayout, QLabel, QPushButton, QTabWidget, QVBoxLayout, QWidget,
)

from app.services import catalogs as svc
from app.services.auth import CurrentUser
from app.services.users import ServiceError
from app.ui.admin.catalog_dialogs import (
    GroupTypeDialog, HallDialog, MembershipTypeDialog,
)
from app.ui.widgets import DataTable, ask, show_error, show_info

from PySide6.QtWidgets import QDialog

QDialogAccepted = QDialog.DialogCode.Accepted

class _CatalogTab(QWidget):
    """Общая обвязка: таблица + кнопки."""

    def __init__(self, user: CurrentUser, headers, stretch=0):
        super().__init__()
        self.user = user
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(10)

        self.table = DataTable(headers, stretch_column=stretch)
        self.table.doubleClicked.connect(self.on_edit)
        root.addWidget(self.table, stretch=1)

        bar = QHBoxLayout()
        self.status = QLabel("")
        self.status.setProperty("hint", True)
        bar.addWidget(self.status)
        bar.addStretch()

        add = QPushButton("Добавить")
        add.setProperty("primary", True)
        add.clicked.connect(self.on_add)
        bar.addWidget(add)

        edit = QPushButton("Изменить")
        edit.clicked.connect(self.on_edit)
        bar.addWidget(edit)

        self.extra_button = QPushButton(self.extra_label())
        self.extra_button.clicked.connect(self.on_extra)
        bar.addWidget(self.extra_button)

        root.addLayout(bar)
        self.reload()

    def extra_label(self) -> str:
        return "Удалить"

    def _selected(self):
        row_id = self.table.selected_id()
        if row_id is None:
            show_info(self, "Выбор", "Выберите строку в таблице")
        return row_id

    def _guard(self, fn, *args):
        try:
            fn(*args)
        except ServiceError as e:
            show_error(self, "Ошибка", str(e))
            return False
        return True

    def reload(self):
        raise NotImplementedError

    def on_add(self):
        raise NotImplementedError

    def on_edit(self):
        raise NotImplementedError

    def on_extra(self):
        raise NotImplementedError


class MembershipTypesTab(_CatalogTab):
    def __init__(self, user):
        self._rows = []
        super().__init__(
            user,
            ["Название", "Тип", "Срок / посещений", "Цена", "Продано", "Статус"],
            stretch=0,
        )

    def extra_label(self) -> str:
        return "Вкл / выкл"

    def reload(self):
        self._rows = svc.list_membership_types()
        data = []
        for r in self._rows:
            limit = (
                f"{r.duration_days} дней" if r.kind == "unlimited"
                else f"{r.visits_total} посещений"
            )
            data.append((
                r.name, svc.KIND_LABELS[r.kind], limit,
                f"{r.price:,.0f} ₽".replace(",", " "),
                r.sold_count,
                "Активен" if r.is_active else "Отключён",
            ))
        self.table.fill(data, row_ids=[r.id for r in self._rows])
        self.status.setText(f"Типов абонементов: {len(self._rows)}")

    def _find(self, row_id):
        return next((r for r in self._rows if r.id == row_id), None)

    def on_add(self):
        dialog = MembershipTypeDialog(self)
        if dialog.exec() != QDialogAccepted:
            return
        if self._guard(
            svc.save_membership_type, self.user.id, dialog.get_data(), None
        ):
            self.reload()

    def on_edit(self):
        row_id = self._selected()
        if row_id is None:
            return
        dialog = MembershipTypeDialog(self, row=self._find(row_id))
        if dialog.exec() != QDialogAccepted:
            return
        if self._guard(
            svc.save_membership_type, self.user.id, dialog.get_data(), row_id
        ):
            self.reload()

    def on_extra(self):
        row_id = self._selected()
        if row_id is None:
            return
        if self._guard(svc.toggle_membership_type, self.user.id, row_id):
            self.reload()


class HallsTab(_CatalogTab):
    def __init__(self, user):
        self._rows = []
        super().__init__(
            user, ["Название", "Назначение", "Вместимость", "Занятий"],
            stretch=0,
        )

    def reload(self):
        self._rows = svc.list_halls()
        data = [
            (
                r.name,
                "Групповой" if r.is_group else "Тренажёрный",
                r.capacity if r.capacity else "—",
                r.sessions_count,
            )
            for r in self._rows
        ]
        self.table.fill(data, row_ids=[r.id for r in self._rows])
        self.status.setText(f"Залов: {len(self._rows)}")

    def _find(self, row_id):
        return next((r for r in self._rows if r.id == row_id), None)

    def on_add(self):
        dialog = HallDialog(self)
        if dialog.exec() != QDialogAccepted:
            return
        if self._guard(svc.save_hall, self.user.id, dialog.get_data(), None):
            self.reload()

    def on_edit(self):
        row_id = self._selected()
        if row_id is None:
            return
        dialog = HallDialog(self, row=self._find(row_id))
        if dialog.exec() != QDialogAccepted:
            return
        if self._guard(svc.save_hall, self.user.id, dialog.get_data(), row_id):
            self.reload()

    def on_extra(self):
        row_id = self._selected()
        if row_id is None:
            return
        row = self._find(row_id)
        reply = ask(self, "Удаление", f"Удалить зал «{row.name}»?")
        if not reply:
            return
        if self._guard(svc.delete_hall, self.user.id, row_id):
            self.reload()


class GroupTypesTab(_CatalogTab):
    def __init__(self, user):
        self._rows = []
        super().__init__(
            user, ["Название", "Длительность", "Занятий", "Описание"],
            stretch=3,
        )

    def reload(self):
        self._rows = svc.list_group_types()
        data = [
            (
                r.name, f"{r.duration_minutes} мин",
                r.sessions_count, r.description or "—",
            )
            for r in self._rows
        ]
        self.table.fill(data, row_ids=[r.id for r in self._rows])
        self.status.setText(f"Видов занятий: {len(self._rows)}")

    def _find(self, row_id):
        return next((r for r in self._rows if r.id == row_id), None)

    def on_add(self):
        dialog = GroupTypeDialog(self)
        if dialog.exec() != QDialogAccepted:
            return
        if self._guard(
            svc.save_group_type, self.user.id, dialog.get_data(), None
        ):
            self.reload()

    def on_edit(self):
        row_id = self._selected()
        if row_id is None:
            return
        dialog = GroupTypeDialog(self, row=self._find(row_id))
        if dialog.exec() != QDialogAccepted:
            return
        if self._guard(
            svc.save_group_type, self.user.id, dialog.get_data(), row_id
        ):
            self.reload()

    def on_extra(self):
        row_id = self._selected()
        if row_id is None:
            return
        row = self._find(row_id)
        reply = ask(self, "Удаление", f"Удалить вид занятия «{row.name}»?")
        if not reply:
            return
        if self._guard(svc.delete_group_type, self.user.id, row_id):
            self.reload()


class CatalogsPage(QWidget):
    def __init__(self, user: CurrentUser):
        super().__init__()
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(12)

        title = QLabel("Справочники")
        title.setProperty("h1", True)
        root.addWidget(title)

        tabs = QTabWidget()
        tabs.addTab(MembershipTypesTab(user), "Типы абонементов")
        tabs.addTab(HallsTab(user), "Залы")
        tabs.addTab(GroupTypesTab(user), "Виды занятий")
        root.addWidget(tabs, stretch=1)