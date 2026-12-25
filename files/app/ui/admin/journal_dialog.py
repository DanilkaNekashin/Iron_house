from datetime import date, timedelta

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (
    QAbstractItemView, QDialog, QHBoxLayout, QHeaderView, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget,
)

from app.services import section as svc
from app.services.users import ServiceError
from app.ui.admin.record_dialog import RecordDialog
from app.ui.theme import (
    BORDER, FIELD, SUCCESS_BG, SUCCESS_FG, SURFACE_SM, TEXT,
    TEXT_DISABLED, TEXT_MUTED,
)
from app.ui.widgets import DataTable, ask, show_error, show_info


class JournalDialog(QDialog):
    """Журнал посещений и результатов спортсмена секции."""

    def __init__(self, parent, member_id: int, full_name: str,
                 actor_id: int, gender: str, joined_at: date):
        super().__init__(parent)
        self.member_id = member_id
        self.actor_id = actor_id
        self.full_name = full_name
        self.gender = gender
        self.joined_at = joined_at
        self._offset = 0
        self.setWindowTitle(f"Спортсмен — {full_name}")
        self.setMinimumSize(800, 620)
        self._build_ui()
        self.reload()
        self.reload_records()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(12)

        title = QLabel(self.full_name)
        title.setProperty("h1", True)
        root.addWidget(title)

        subtitle = QLabel(
            f"{svc.GENDER_LABELS[self.gender]} · "
            f"в секции с {self.joined_at:%d.%m.%Y}"
        )
        subtitle.setProperty("muted", True)
        root.addWidget(subtitle)

        tabs = QTabWidget()
        tabs.addTab(self._build_journal_tab(), "Посещаемость")
        tabs.addTab(self._build_records_tab(), "Результаты")
        root.addWidget(tabs, stretch=1)

        close_bar = QHBoxLayout()
        close_bar.addStretch()
        close_btn = QPushButton("Закрыть")
        close_btn.setProperty("primary", True)
        close_btn.clicked.connect(self.accept)
        close_bar.addWidget(close_btn)
        root.addLayout(close_bar)

    # ---------- вкладка посещаемости ----------

    def _build_journal_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 12, 0, 0)
        layout.setSpacing(10)

        hint = QLabel(
            "Нажмите на клетку, чтобы отметить посещение. "
            "Будущие тренировки недоступны."
        )
        hint.setProperty("muted", True)
        layout.addWidget(hint)

        bar = QHBoxLayout()
        prev_btn = QPushButton("←")
        prev_btn.setMaximumWidth(42)
        prev_btn.clicked.connect(lambda: self._shift(-1))
        bar.addWidget(prev_btn)

        self.week_label = QLabel("")
        self.week_label.setProperty("h2", True)
        self.week_label.setMinimumWidth(200)
        self.week_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        bar.addWidget(self.week_label)

        next_btn = QPushButton("→")
        next_btn.setMaximumWidth(42)
        next_btn.clicked.connect(lambda: self._shift(1))
        bar.addWidget(next_btn)

        today_btn = QPushButton("Текущая неделя")
        today_btn.clicked.connect(lambda: self._shift(None))
        bar.addWidget(today_btn)
        bar.addStretch()
        layout.addLayout(bar)

        self.table = QTableWidget(2, 7)
        self.table.setHorizontalHeaderLabels(svc.WEEKDAYS)
        self.table.setVerticalHeaderLabels(
            [svc.PART_LABELS["morning"], svc.PART_LABELS["evening"]]
        )
        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.table.setSelectionMode(
            QAbstractItemView.SelectionMode.NoSelection
        )
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.table.verticalHeader().setDefaultSectionSize(56)
        self.table.verticalHeader().setFixedWidth(150)
        self.table.setStyleSheet(
            f"QTableWidget {{ background: {FIELD};"
            f" border: 1px solid {BORDER}; border-radius: 8px;"
            f" gridline-color: {BORDER}; }}"
            f"QHeaderView::section {{ background: {SURFACE_SM};"
            f" color: {TEXT}; padding: 8px; border: none;"
            f" font-weight: 600; }}"
        )
        self.table.setCursor(Qt.CursorShape.PointingHandCursor)
        self.table.cellClicked.connect(self.on_cell_clicked)
        layout.addWidget(self.table)

        self.week_stat = QLabel("")
        self.week_stat.setProperty("h2", True)
        layout.addWidget(self.week_stat)

        self.total_stat = QLabel("")
        self.total_stat.setProperty("muted", True)
        layout.addWidget(self.total_stat)

        layout.addStretch()
        return page

    def _monday(self) -> date:
        today = date.today()
        monday = today - timedelta(days=today.weekday())
        return monday + timedelta(weeks=self._offset)

    def _shift(self, delta):
        self._offset = 0 if delta is None else self._offset + delta
        self.reload()

    def reload(self):
        monday = self._monday()
        sunday = monday + timedelta(days=6)
        self.week_label.setText(f"{monday:%d.%m} — {sunday:%d.%m.%Y}")

        self.data = svc.week_journal(self.member_id, monday)
        today = date.today()

        for row, part in enumerate(svc.PARTS):
            for col in range(7):
                day = monday + timedelta(days=col)
                marked = (day, part) in self.data.marks
                markable = svc.is_markable(self.data, day, part)

                text_value = "✓" if marked else ("—" if markable else "")
                item = QTableWidgetItem(text_value)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                font = item.font()
                font.setPointSize(16)
                font.setBold(marked)
                item.setFont(font)

                if marked:
                    item.setBackground(QBrush(QColor(SUCCESS_BG)))
                    item.setForeground(QBrush(QColor(SUCCESS_FG)))
                elif not markable:
                    item.setForeground(QBrush(QColor(TEXT_DISABLED)))
                else:
                    item.setForeground(QBrush(QColor(TEXT_MUTED)))

                if day == today:
                    item.setToolTip("Сегодня")

                self.table.setItem(row, col, item)

        self.week_stat.setText(
            f"За неделю: {self.data.week_attended} "
            f"из {self.data.week_possible} тренировок"
        )
        self.total_stat.setText(
            f"Всего с момента приёма "
            f"({self.data.joined_at:%d.%m.%Y}): "
            f"{self.data.total_attended} из {self.data.total_possible}"
        )

    def on_cell_clicked(self, row: int, col: int):
        part = svc.PARTS[row]
        day = self._monday() + timedelta(days=col)
        try:
            svc.toggle_attendance(self.actor_id, self.member_id, day, part)
        except ServiceError as e:
            show_info(self, "Отметка невозможна", str(e))
            return
        self.reload()

    # ---------- вкладка результатов ----------

    def _build_records_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 12, 0, 0)
        layout.setSpacing(10)

        bar = QHBoxLayout()
        self.records_stat = QLabel("")
        self.records_stat.setProperty("h2", True)
        bar.addWidget(self.records_stat)
        bar.addStretch()

        add = QPushButton("Внести результат")
        add.setProperty("primary", True)
        add.clicked.connect(self.on_add_record)
        bar.addWidget(add)

        remove = QPushButton("Удалить")
        remove.clicked.connect(self.on_delete_record)
        bar.addWidget(remove)

        layout.addLayout(bar)

        self.records_table = DataTable(
            ["Дата", "Кат.", "Рывок", "Толчок", "Сумма",
             "Разряд", "Примечание"],
            stretch_column=6,
        )
        layout.addWidget(self.records_table, stretch=1)
        return page

    def reload_records(self):
        rows = svc.list_records(self.member_id)
        self.records_table.fill(
            [
                (
                    r.record_date.strftime("%d.%m.%Y"),
                    f"{r.weight_class} кг",
                    f"{r.snatch}", f"{r.clean_and_jerk}",
                    f"{r.total} кг",
                    r.rank_code or "—",
                    r.note or "—",
                )
                for r in rows
            ],
            row_ids=[r.id for r in rows],
        )
        if rows:
            best = max(r.total for r in rows)
            current = rows[0]
            self.records_stat.setText(
                f"Лучшая сумма: {best} кг  ·  "
                f"текущий разряд: {current.rank_code or 'нет'}"
            )
        else:
            self.records_stat.setText("Результатов пока нет")

    def on_add_record(self):
        dialog = RecordDialog(
            self, self.member_id, self.full_name,
            self.gender, self.joined_at,
        )
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        d = dialog.get_data()
        try:
            svc.add_record(
                self.actor_id, self.member_id, d["record_date"],
                d["weight_class"], d["snatch"], d["clean_and_jerk"],
                d["note"],
            )
        except ServiceError as e:
            show_error(self, "Ошибка", str(e))
            return
        self.reload_records()

    def on_delete_record(self):
        record_id = self.records_table.selected_id()
        if record_id is None:
            show_info(self, "Выбор", "Выберите результат")
            return
        reply = ask(self, "Удаление", "Удалить запись о результате?")
        if not reply:
            return
        try:
            svc.delete_record(self.actor_id, record_id)
        except ServiceError as e:
            show_error(self, "Ошибка", str(e))
            return
        self.reload_records()