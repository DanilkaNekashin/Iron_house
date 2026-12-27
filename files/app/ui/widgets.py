import re

from PySide6.QtCore import (
    QDate, QDateTime, QLocale, QPointF, QRectF, QTime, Qt, QTimer,
)
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter
from PySide6.QtWidgets import (
    QAbstractItemView, QHeaderView, QMessageBox, QTableWidget,
    QStyledItemDelegate, QStyleOptionViewItem, QTableWidgetItem, QWidget,
)

from app.ui.theme import (
    ACCENT, BG, BORDER, DANGER_FG, STATUS_COLORS, SUCCESS_FG, TEXT, TEXT_MUTED,
    TEXT_HINT, GLOW,
)

DATE_RE = re.compile(
    r"(\d{2})\.(\d{2})\.(\d{4})"
    r"(?:\s+(\d{2}):(\d{2})(?::(\d{2}))?)?$"
)


def _box(parent, title: str, text: str, accent: str) -> QMessageBox:
    """Окно сообщения без системного значка.

    Значок — это и есть источник системного звука Windows: по его типу
    ОС выбирает, какой звук проиграть. NoIcon → тишина.
    """
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Icon.NoIcon)
    box.setWindowTitle(title)
    box.setText(text)
    box.setStyleSheet(
        f"QMessageBox {{ background-color: {BG};"
        f" border-left: 3px solid {accent}; }}"
    )
    return box


def show_error(parent, title: str, text: str) -> None:
    box = _box(parent, title, text, DANGER_FG)
    box.setStandardButtons(QMessageBox.StandardButton.Ok)
    box.exec()


def show_info(parent, title: str, text: str) -> None:
    box = _box(parent, title, text, SUCCESS_FG)
    box.setStandardButtons(QMessageBox.StandardButton.Ok)
    box.exec()


def ask(parent, title: str, text: str, default_yes: bool = False) -> bool:
    """Вопрос «Да/Нет». True — пользователь подтвердил."""
    box = _box(parent, title, text, ACCENT)
    box.setStandardButtons(
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
    )
    box.button(QMessageBox.StandardButton.Yes).setText("Да")
    box.button(QMessageBox.StandardButton.No).setText("Нет")
    box.setDefaultButton(
        QMessageBox.StandardButton.Yes if default_yes
        else QMessageBox.StandardButton.No
    )
    return box.exec() == QMessageBox.StandardButton.Yes


def link_date_range(date_from, date_to):
    """Не даёт выбрать «с» позже «по». Возвращает функцию пересчёта границ
    — её вызывают вручную, если даты меняли с заблокированными сигналами."""
    def sync(*_):
        date_to.setMinimumDate(date_from.date())
        date_from.setMaximumDate(date_to.date())

    date_from.dateChanged.connect(sync)
    date_to.dateChanged.connect(sync)
    sync()
    return sync


def _clock_font(pixel_size: int, weight: QFont.Weight) -> QFont:
    font = QFont("Segoe UI")
    font.setPixelSize(pixel_size)
    font.setWeight(weight)
    # табличные цифры: у Segoe UI «1» уже «4», и без этого время
    # сдвигалось бы при каждой смене секунды
    font.setFeature(QFont.Tag("tnum"), 1)
    return font


class HeaderClock(QWidget):
    """Часы для шапки: время с секундами и дата под ним.

    Рисуются вручную — глобальный QSS задаёт всем виджетам font-size
    и перебил бы размер шрифта у обычного QLabel.
    """

    PAD = 16

    def __init__(self, parent=None):
        super().__init__(parent)
        self._ru = QLocale(QLocale.Language.Russian, QLocale.Country.Russia)
        self._time_font = _clock_font(17, QFont.Weight.DemiBold)
        self._date_font = _clock_font(11, QFont.Weight.Normal)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedWidth(self.PAD + self._widest_text())

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._tick)
        self._tick()

    def _date_text(self, day: QDate) -> str:
        text = self._ru.toString(day, "dddd, d MMMM")
        return text[:1].upper() + text[1:]

    def _widest_text(self) -> int:
        """Ширина под самую длинную дату — чтобы шапка не прыгала."""
        date_fm = QFontMetricsF(self._date_font)
        weekday = max(
            date_fm.horizontalAdvance(
                self._ru.dayName(d, QLocale.FormatType.LongFormat).capitalize()
            )
            for d in range(1, 8)
        )
        month = max(
            date_fm.horizontalAdvance(
                self._ru.toString(QDate(2026, m, 28), "d MMMM")
            )
            for m in range(1, 13)
        )
        widest_date = weekday + date_fm.horizontalAdvance(", ") + month
        widest_time = QFontMetricsF(self._time_font).horizontalAdvance(
            "00:00:00"
        )
        return int(max(widest_date, widest_time)) + 2

    def _tick(self):
        self.update()
        # следующий тик — ровно на границе секунды, а не «через 1000 мс»
        self._timer.start(1000 - QTime.currentTime().msec())

    def paintEvent(self, event):
        now = QDateTime.currentDateTime()
        time_fm = QFontMetricsF(self._time_font)
        date_fm = QFontMetricsF(self._date_font)

        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)

        middle = self.height() / 2
        p.setPen(QColor(BORDER))
        p.drawLine(QPointF(0.5, middle - 15), QPointF(0.5, middle + 15))

        block = time_fm.ascent() + 3 + date_fm.height()
        top = middle - block / 2
        time_base = top + time_fm.ascent()

        hours_minutes = now.toString("HH:mm")
        p.setFont(self._time_font)
        p.setPen(QColor(TEXT))
        p.drawText(QPointF(self.PAD, time_base), hours_minutes)
        p.setPen(QColor(TEXT_MUTED))
        p.drawText(
            QPointF(
                self.PAD + time_fm.horizontalAdvance(hours_minutes),
                time_base,
            ),
            now.toString(":ss"),
        )

        p.setFont(self._date_font)
        p.drawText(
            QPointF(self.PAD, time_base + 3 + date_fm.ascent()),
            self._date_text(now.date()),
        )


def _sort_key(text: str):
    """Число или дата из ячейки — иначе None и сравнение как текста."""
    t = text.strip()
    m = DATE_RE.match(t)
    if m:
        return (
            int(m[3]), int(m[2]), int(m[1]),
            int(m[4] or 0), int(m[5] or 0), int(m[6] or 0),
        )
    cleaned = (
        t.replace(" ", "").replace(" ", "")
        .replace("₽", "").replace("%", "").replace(",", ".")
    )
    try:
        return float(cleaned)
    except ValueError:
        return None


class _Cell(QTableWidgetItem):
    """Ячейка, которая сортируется по значению, а не по тексту.

    Таблицы получают уже отформатированные строки («10 000 ₽»,
    «19.08.2026»), и обычный QTableWidgetItem сравнивал бы их посимвольно.
    """

    def __lt__(self, other: QTableWidgetItem) -> bool:
        mine, theirs = _sort_key(self.text()), _sort_key(other.text())
        if mine is None or theirs is None or type(mine) is not type(theirs):
            return self.text() < other.text()
        return mine < theirs


class StatusDelegate(QStyledItemDelegate):
    """Цветной статус без отдельных виджетов и изменения данных ячейки."""

    tones = {
        "ok": {"Активен", "Работает", "Посетил", "Проведено", "Проведена"},
        "pending": {"Записан", "Запланировано", "Запланирована", "Ожидается"},
        "bad": {"Отменено", "Отменена", "Заблокирован", "Не явился"},
        "off": {"Истёк", "Израсходован", "Закрыт администратором",
                "Отключён", "Уволен"},
    }

    def sizeHint(self, option, index):
        size = super().sizeHint(option, index)
        size.setWidth(option.fontMetrics.horizontalAdvance(index.data() or "")
                      + 42)
        return size

    def paint(self, painter, option, index):
        text = index.data() or ""
        tone = next((k for k, values in self.tones.items() if text in values),
                    "off")
        bg, fg = STATUS_COLORS[tone]
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        opt.text = ""
        from PySide6.QtWidgets import QStyle
        opt.widget.style().drawControl(
            QStyle.ControlElement.CE_ItemViewItem, opt, painter, opt.widget
        )
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        font = option.font
        font.setPixelSize(12)
        font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(font)
        fm = painter.fontMetrics()
        width = min(option.rect.width() - 8, fm.horizontalAdvance(text) + 29)
        rect = QRectF(0, 0, width, 22)
        rect.moveCenter(QRectF(option.rect).center())
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(bg))
        painter.drawRoundedRect(rect, 11, 11)
        painter.setBrush(QColor(fg))
        painter.drawEllipse(QPointF(rect.left() + 10, rect.center().y()), 3, 3)
        painter.setPen(QColor(fg))
        painter.drawText(
            rect.adjusted(18, 0, -4, 0),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            fm.elidedText(text, Qt.TextElideMode.ElideRight, width - 22),
        )
        painter.restore()


class DataTable(QTableWidget):
    """Таблица только для чтения с выделением строк целиком."""

    def __init__(self, headers: list[str], stretch_column: int = -1):
        super().__init__()
        self._headers = headers
        self.empty_text = "Нет данных для отображения"
        self.setMouseTracking(True)
        self.setShowGrid(False)
        self.setWordWrap(False)
        self.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.verticalHeader().setDefaultSectionSize(34)
        self.setColumnCount(len(headers))
        self.setHorizontalHeaderLabels(headers)
        if "Статус" in headers:
            self.status_delegate = StatusDelegate(self)
            self.setItemDelegateForColumn(
                headers.index("Статус"), self.status_delegate
            )
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        self.setAlternatingRowColors(True)
        self.verticalHeader().setVisible(False)
        self.setSortingEnabled(True)


        header = self.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        if stretch_column >= 0:
            header.setSectionResizeMode(
                stretch_column, QHeaderView.ResizeMode.Stretch
            )

    def paintEvent(self, event):
        super().paintEvent(event)
        area = self.viewport().rect()
        if self.rowCount() == 0 and area.height() >= 19:
            with QPainter(self.viewport()) as painter:
                painter.setPen(QColor(TEXT_HINT))
                if area.height() >= 96:
                    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                    x, y = area.center().x(), area.center().y() - 17
                    painter.setPen(QColor(GLOW))
                    painter.drawRoundedRect(x - 13, y - 10, 26, 20, 4, 4)
                    painter.drawLine(x - 7, y - 3, x + 7, y - 3)
                    painter.drawLine(x - 7, y + 3, x + 2, y + 3)
                    painter.setPen(QColor(TEXT_HINT))
                    area.adjust(0, 34, 0, 0)
                painter.drawText(area, Qt.AlignCenter, self.empty_text)

    def fill(self, rows: list[tuple], row_ids: list[int] | None = None):
        """Заполняет таблицу. row_ids — id записей, скрытые от пользователя."""
        self.setSortingEnabled(False)
        self.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, value in enumerate(row):
                item = _Cell("" if value is None else str(value))
                if item.text():
                    item.setToolTip(item.text())
                if item.text().endswith(("₽", "%")):
                    item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                if row_ids is not None and c == 0:
                    item.setData(Qt.ItemDataRole.UserRole, row_ids[r])
                self.setItem(r, c, item)
        self.setSortingEnabled(True)

    def selected_id(self) -> int | None:
        """Возвращает id выделенной записи или None."""
        row = self.currentRow()
        if row < 0:
            return None
        item = self.item(row, 0)
        return None if item is None else item.data(Qt.ItemDataRole.UserRole)