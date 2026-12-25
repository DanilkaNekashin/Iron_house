from datetime import date, datetime, timedelta

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QDialog, QHBoxLayout, QHeaderView, QLabel, QListWidget,
    QListWidgetItem, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout,
    QWidget,
)

from app.services import templates as svc
from app.services.auth import CurrentUser
from app.services.users import ServiceError
from app.ui.admin.template_dialog import CellDialog
from app.ui.theme import ACCENT, BORDER, FIELD, SURFACE_SM, TEXT
from app.ui.widgets import ask, show_error, show_info


class TemplatePage(QWidget):
    def __init__(self, user: CurrentUser):
        super().__init__()
        self.user = user
        self.cells: dict[tuple[int, int], svc.TemplateCell] = {}
        self._offset = 1          # по умолчанию — следующая неделя
        self._build_ui()
        self.refresh_grid()

    # ---------- интерфейс ----------

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(12)

        title = QLabel("Конструктор расписания")
        title.setProperty("h1", True)
        root.addWidget(title)

        hint = QLabel(
            "Выберите занятие слева, затем кликните по клетке сетки. "
            "Повторный клик по занятой клетке открывает её для правки."
        )
        hint.setProperty("muted", True)
        hint.setWordWrap(True)
        root.addWidget(hint)

        body = QHBoxLayout()
        body.setSpacing(14)

        # --- палитра ---
        left = QVBoxLayout()
        left.setSpacing(8)

        palette_title = QLabel("Виды занятий")
        palette_title.setProperty("h2", True)
        left.addWidget(palette_title)

        self.palette = QListWidget()
        self.palette.setFixedWidth(215)
        self.palette.setCursor(Qt.CursorShape.PointingHandCursor)
        for gid, name, minutes in svc.group_types_for_blocks():
            item = QListWidgetItem(f"{name}\n{minutes} мин")
            item.setData(Qt.ItemDataRole.UserRole, gid)
            self.palette.addItem(item)
        if self.palette.count():
            self.palette.setCurrentRow(0)
        left.addWidget(self.palette, stretch=1)

        clear_btn = QPushButton("Очистить клетку")
        clear_btn.clicked.connect(self.on_clear_cell)
        left.addWidget(clear_btn)

        clear_all = QPushButton("Очистить всё")
        clear_all.clicked.connect(self.on_clear_all)
        left.addWidget(clear_all)

        body.addLayout(left)

        # --- сетка ---
        right = QVBoxLayout()
        right.setSpacing(8)

        self.grid = QTableWidget(len(svc.HOURS), 7)
        self.grid.setHorizontalHeaderLabels(svc.WEEKDAYS)
        self.grid.setVerticalHeaderLabels(
            [f"{h:02d}:00" for h in svc.HOURS]
        )
        self.grid.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.grid.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        self.grid.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.grid.verticalHeader().setDefaultSectionSize(46)
        self.grid.verticalHeader().setFixedWidth(58)
        self.grid.setStyleSheet(
            f"QTableWidget {{ background: {FIELD};"
            f" border: 1px solid {BORDER}; border-radius: 8px;"
            f" gridline-color: {BORDER}; }}"
            f"QHeaderView::section {{ background: {SURFACE_SM};"
            f" color: {TEXT}; padding: 6px; border: none;"
            f" font-weight: 600; }}"
        )
        self.grid.cellClicked.connect(self.on_cell_clicked)
        right.addWidget(self.grid, stretch=1)

        body.addLayout(right, stretch=1)
        root.addLayout(body, stretch=1)

        # --- нижняя панель ---
        bar = QHBoxLayout()

        self.counter = QLabel("")
        self.counter.setProperty("hint", True)
        bar.addWidget(self.counter)

        bar.addStretch()

        load_btn = QPushButton("Загрузить шаблон")
        load_btn.clicked.connect(self.on_load)
        bar.addWidget(load_btn)

        save_btn = QPushButton("Сохранить шаблон")
        save_btn.clicked.connect(self.on_save)
        bar.addWidget(save_btn)

        bar.addSpacing(18)

        prev_btn = QPushButton("←")
        prev_btn.setMaximumWidth(40)
        prev_btn.clicked.connect(lambda: self._shift(-1))
        bar.addWidget(prev_btn)

        self.week_label = QLabel("")
        self.week_label.setMinimumWidth(160)
        self.week_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        bar.addWidget(self.week_label)

        next_btn = QPushButton("→")
        next_btn.setMaximumWidth(40)
        next_btn.clicked.connect(lambda: self._shift(1))
        bar.addWidget(next_btn)

        apply_btn = QPushButton("Подтвердить")
        apply_btn.setProperty("primary", True)
        apply_btn.setMinimumHeight(34)
        apply_btn.clicked.connect(self.on_apply)
        bar.addWidget(apply_btn)

        root.addLayout(bar)
        self._update_week_label()

    # ---------- неделя ----------

    def _monday(self) -> date:
        today = date.today()
        monday = today - timedelta(days=today.weekday())
        return monday + timedelta(weeks=self._offset)

    def _shift(self, delta: int):
        self._offset += delta
        self._update_week_label()

    def _update_week_label(self):
        start = self._monday()
        end = start + timedelta(days=6)
        self.week_label.setText(f"{start:%d.%m} — {end:%d.%m.%Y}")

    # ---------- сетка ----------

    def refresh_grid(self):
        self.grid.clearContents()
        for (weekday, hour), cell in self.cells.items():
            if hour not in svc.HOURS:
                continue
            row = svc.HOURS.index(hour)
            item = QTableWidgetItem(cell.label())
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item.setBackground(Qt.GlobalColor.transparent)
            item.setData(Qt.ItemDataRole.BackgroundRole, None)
            self.grid.setItem(row, weekday, item)
            widget_item = self.grid.item(row, weekday)
            widget_item.setForeground(Qt.GlobalColor.white)
        self._paint_cells()
        self.counter.setText(f"Занятий в шаблоне: {len(self.cells)}")

    def _paint_cells(self):
        from PySide6.QtGui import QBrush, QColor
        accent = QBrush(QColor(ACCENT))
        text = QBrush(QColor(TEXT))
        for (weekday, hour) in self.cells:
            if hour not in svc.HOURS:
                continue
            row = svc.HOURS.index(hour)
            item = self.grid.item(row, weekday)
            if item:
                item.setBackground(accent)
                item.setForeground(text)

    def on_cell_clicked(self, row: int, col: int):
        hour = svc.HOURS[row]
        key = (col, hour)
        existing = self.cells.get(key)

        gtype_id = None
        if existing is None:
            current = self.palette.currentItem()
            if current is None:
                show_info(
                    self, "Выбор", "Выберите вид занятия слева"
                )
                return
            gtype_id = current.data(Qt.ItemDataRole.UserRole)

        dialog = CellDialog(
            self, weekday=col, hour=hour,
            group_type_id=gtype_id, cell=existing,
        )
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        cell = dialog.get_cell()
        conflict = self._find_conflict(cell, skip_key=key)
        if conflict:
            show_error(self, "Конфликт", conflict)
            return

        self.cells[key] = cell
        self.refresh_grid()

    def _find_conflict(self, cell, skip_key) -> str | None:
        """Проверяет пересечения по времени внутри одного дня."""
        new_start = datetime.combine(date.today(), cell.start_time)
        new_end = new_start + timedelta(minutes=cell.duration)

        for key, other in self.cells.items():
            if key == skip_key or other.weekday != cell.weekday:
                continue
            start = datetime.combine(date.today(), other.start_time)
            end = start + timedelta(minutes=other.duration)
            if new_start < end and new_end > start:
                return (
                    f"Пересечение с занятием «{other.type_name}» "
                    f"({other.start_time:%H:%M}–{end:%H:%M}). "
                    "Групповой зал один, занятия не могут идти одновременно."
                )
        return None

    def on_clear_cell(self):
        row = self.grid.currentRow()
        col = self.grid.currentColumn()
        if row < 0 or col < 0:
            show_info(self, "Выбор", "Выберите клетку в сетке")
            return
        key = (col, svc.HOURS[row])
        if key not in self.cells:
            return
        del self.cells[key]
        self.refresh_grid()

    def on_clear_all(self):
        if not self.cells:
            return
        reply = ask(self, "Очистка", "Очистить всю сетку?")
        if not reply:
            return
        self.cells.clear()
        self.refresh_grid()

    # ---------- шаблон ----------

    def on_save(self):
        if not self.cells:
            show_info(
                self, "Сохранение", "Сетка пуста — нечего сохранять"
            )
            return
        svc.save_template(self.user.id, list(self.cells.values()))
        show_info(
            self, "Готово",
            f"Шаблон сохранён. Занятий: {len(self.cells)}",
        )

    def on_load(self):
        loaded = svc.load_template()
        if not loaded:
            show_info(
                self, "Загрузка", "Сохранённого шаблона нет"
            )
            return
        if self.cells:
            reply = ask(
                self, "Загрузка",
                "Текущая сетка будет заменена. Продолжить?",
                default_yes=True,
            )
            if not reply:
                return
        self.cells = {
            (c.weekday, c.start_time.hour): c for c in loaded
        }
        self.refresh_grid()

    def on_apply(self):
        if not self.cells:
            show_info(
                self, "Подтверждение", "Сетка пуста"
            )
            return

        monday = self._monday()
        end = monday + timedelta(days=6)

        reply = ask(
            self, "Подтверждение расписания",
            f"Перенести {len(self.cells)} занятий "
            f"в расписание на неделю {monday:%d.%m} — {end:%d.%m.%Y}?",
            default_yes=True,
        )
        if not reply:
            return

        try:
            result = svc.apply_template(
                self.user.id, list(self.cells.values()), monday
            )
        except ServiceError as e:
            show_error(self, "Ошибка", str(e))
            return

        text = f"Создано занятий: {result.created}"
        if result.skipped:
            text += f"\nПропущено (уже есть): {result.skipped}"
        if result.conflicts:
            text += f"\n\nКонфликты ({len(result.conflicts)}):\n"
            text += "\n".join(result.conflicts[:10])
            if len(result.conflicts) > 10:
                text += f"\n… и ещё {len(result.conflicts) - 10}"

        show_info(self, "Расписание сформировано", text)