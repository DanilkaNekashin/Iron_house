"""Печатные формы IRON HOUSE, формат А4."""
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QIODevice, QMarginsF, QRectF, QSaveFile, Qt
from PySide6.QtGui import (
    QColor, QFont, QFontMetricsF, QImage, QPageSize, QPainter, QPdfWriter,
)

from app.ui.theme import resource_path

W = 520
RED = "#801e24"
INK = "#241d1e"
GREY = "#675e60"
RULE = "#d9cdca"
PALE = "#f6eeeb"
WHITE = "#ffffff"
LEFT = Qt.AlignLeft | Qt.AlignVCenter
RIGHT = Qt.AlignRight | Qt.AlignVCenter
WRAP = Qt.TextWordWrap


def font(size, bold=False):
    face = QFont("Segoe UI")
    face.setPixelSize(size)
    face.setBold(bold)
    return face


def row_height(widths, row):
    metrics = QFontMetricsF(font(10, True))
    heights = [metrics.boundingRect(
        QRectF(0, 0, width - 14, 2000), int(LEFT) | (Qt.TextWrapAnywhere if any(
            metrics.horizontalAdvance(w) > width - 14
            for w in str(value).split()) else WRAP), str(value)
    ).height() for width, value in zip(widths, row)]
    return max(18, int(max(heights)) + 4)


def paginate(tables):
    # Оставляем место для подписи. Заголовок повторяется после переноса.
    pages = [[]]
    remaining = 485
    for table in tables:
        rows = [(row, False) for row in table.rows]
        if not rows:
            rows.append((("Нет данных за выбранный период",), False))
        elif table.total:
            rows.append((table.total, True))
        height = row_height(table.widths, table.labels)
        sizes = [row_height(table.widths if len(r) > 1 else (W,), r)
                 for r, _ in rows]
        start = 0
        while start < len(rows):
            overhead = 34 + height
            required = sum(sizes[start:]) + overhead
            if pages[-1] and (
                remaining < overhead + sum(sizes[start:start + 2])
                or remaining < required <= 485
            ):
                pages.append([])
                remaining = 485
            end = start
            used = overhead
            while end < len(rows) and used + sizes[end] <= remaining:
                used += sizes[end]
                end += 1
            if end == start:
                raise ValueError("Строка таблицы не помещается на листе А4.")
            if end == len(rows) - 1 and end - start > 1:
                end -= 1
                used -= sizes[end]
            pages[-1].append((table, start, rows[start:end]))
            remaining -= used
            start = end
            if start < len(rows):
                pages.append([])
                remaining = 485
    return pages


class Sheet:
    def __init__(self, painter):
        self.p = painter
        self.logo = QImage(resource_path("logo.png")).scaledToWidth(240, Qt.SmoothTransformation)

    def box(self, x, y, width, height, color):
        self.p.fillRect(QRectF(x, y, width, height), QColor(color))

    def text(self, x, y, width, height, value, size=10,
             bold=False, color=INK, right=False):
        flags = int(RIGHT if right else LEFT) | WRAP
        self.p.setPen(QColor(color))
        self.p.setFont(font(size, bold))
        rect = QRectF(x, y, width, height)
        if any(self.p.fontMetrics().horizontalAdvance(word) > width
               for word in str(value).split()):
            flags |= Qt.TextWrapAnywhere
        while size > 7 and self.p.boundingRect(
            rect, flags, str(value)
        ).height() > height:
            size -= 1
            self.p.setFont(font(size, bold))
        self.p.drawText(rect, flags, str(value))

    def header(self, report, number, period, author, stamp):
        self.p.drawImage(QRectF(0, 28, 46, 41), self.logo)
        self.text(54, 26, 250, 25, "IRON HOUSE", 19, True, RED)
        self.text(55, 50, 245, 15, "СПОРТИВНЫЙ ЗАЛ", 9, True, GREY)
        self.text(300, 27, 220, 17, "ОТЧЁТ № " + number, 11, True, RED, True)
        self.text(300, 46, 220, 17, stamp, 10, False, GREY, True)
        self.box(0, 76, W, 2, RED)
        self.text(0, 85, W, 30, report.title, 20, True)
        self.text(0, 118, 236, 14, "Отчётный период", 9, False, GREY)
        self.text(0, 131, 234, 20, period, 12, True)
        self.text(244, 118, 276, 14, "Составил администратор", 9, False, GREY)
        self.text(244, 131, 276, 20, author, 11, True)
        self.text(0, 155, W, 30, report.note, 10, False, GREY)
        self.box(0, 195, W, 53, PALE)
        for i, (label, value) in enumerate(report.metrics):
            x = i * W / 3
            if i:
                self.box(x, 205, 0.7, 33, RULE)
            self.text(x + 10, 200, 154, 24, value, 15, True, RED)
            self.text(x + 10, 224, 154, 17, label, 9, False, GREY)
        self.y = 259

    def row(self, widths, values, fill, color=INK, bold=False):
        height = row_height(widths, values)
        self.box(0, self.y, W, height, fill)
        x = 0
        for i, (width, value) in enumerate(zip(widths, values)):
            self.text(x + 6, self.y, width - 12, height, value, 10,
                      bold, color, i > 0)
            x += width
        self.y += height
        self.box(0, self.y - 0.45, W, 0.45, RULE)

    def table(self, table, start, rows):
        suffix = " (продолжение)" if start else ""
        self.text(0, self.y, W, 24, table.title + suffix, 12, True)
        self.y += 24
        self.row(table.widths, table.labels, RED, WHITE, True)
        for i, (row, total) in enumerate(rows):
            widths = table.widths if len(row) > 1 else (W,)
            fill = PALE if total else ("#faf8f7" if i % 2 else WHITE)
            self.row(widths, row, fill, RED if total else INK, total)
        self.y += 10

    def footer(self, signed, author, page, count):
        if signed:
            y = min(755, self.y + 35)
            self.box(0, y, 125, 0.6, GREY)
            self.text(0, y + 3, 140, 15, "Подпись", 9, False, GREY)
            self.text(142, y - 23, 250, 21, author, 10)
            self.box(142, y, 250, 0.6, GREY)
            self.text(142, y + 3, 250, 15, "Ответственное лицо", 9, False, GREY)
            self.box(414, y, 106, 0.6, GREY)
            self.text(414, y + 3, 106, 15, "Дата", 9, False, GREY)
        self.box(0, 788, W, 0.7, RULE)
        self.text(0, 794, 320, 15, "IRON HOUSE   /   Для внутреннего использования",
                  9, False, GREY)
        self.text(350, 794, 170, 15, f"Лист {page} из {count}",
                  9, True, RED, True)


def save_report(path, reports, period, author):
    path = Path(path)
    if path.suffix.lower() != ".pdf":
        path = Path(str(path) + ".pdf")
    pages = []
    for report in reports:
        parts = paginate(report.tables)
        for i, tables in enumerate(parts):
            pages.append((report, tables, i == len(parts) - 1))

    now = datetime.now()
    number = now.strftime("%Y%m%d-%H%M%S-%f")[:-3]
    stamp = now.strftime("%d.%m.%Y  в  %H:%M")
    dates = f"{period[0]:%d.%m.%Y}  –  {period[1]:%d.%m.%Y}"
    output = QSaveFile(str(path))
    if not output.open(QIODevice.WriteOnly):
        raise OSError(output.errorString())
    writer = QPdfWriter(output)
    writer.setPageSize(QPageSize(QPageSize.A4))
    writer.setResolution(288)
    writer.setPageMargins(QMarginsF(0, 0, 0, 0))
    writer.setCreator("IRON HOUSE")
    writer.setTitle(reports[0].title if len(reports) == 1
                    else "Сводный отчёт о работе зала")
    painter = QPainter(writer)
    if not painter.isActive():
        raise OSError("Не удалось начать формирование PDF.")
    try:
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        painter.scale(4, 4)
        painter.translate(38, 0)
        sheet = Sheet(painter)
        for index, (report, tables, signed) in enumerate(pages, 1):
            if index > 1 and not writer.newPage():
                raise OSError("Ошибка при создании страницы PDF.")
            sheet.header(report, number, dates, author, stamp)
            for table in tables:
                sheet.table(*table)
            sheet.footer(signed, author, index, len(pages))
    finally:
        painter.end()
    del writer
    if not output.commit():
        raise OSError(output.errorString())
    return path

