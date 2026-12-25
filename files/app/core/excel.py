from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

HEADER_FILL = PatternFill("solid", fgColor="861C1C")
HEADER_FONT = Font(color="EDD0AA", bold=True, size=11)
TITLE_FONT = Font(bold=True, size=14)
THIN = Side(style="thin", color="D0D0D0")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def export_tables(
    path: str | Path,
    title: str,
    period: str,
    blocks: list[tuple[str, list[str], list[tuple]]],
) -> Path:
    """blocks: список (заголовок, шапка, строки)."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Отчёт"

    ws["A1"] = "IRON HOUSE"
    ws["A1"].font = Font(bold=True, size=16, color="861C1C")
    ws["A2"] = title
    ws["A2"].font = TITLE_FONT
    ws["A3"] = period
    ws["A4"] = f"Сформирован: {datetime.now():%d.%m.%Y %H:%M}"
    ws["A4"].font = Font(italic=True, size=9, color="777777")

    row = 6
    widths: dict[int, int] = {}

    for block_title, headers, rows in blocks:
        cell = ws.cell(row=row, column=1, value=block_title)
        cell.font = Font(bold=True, size=12)
        row += 1

        for col, name in enumerate(headers, start=1):
            c = ws.cell(row=row, column=col, value=name)
            c.fill = HEADER_FILL
            c.font = HEADER_FONT
            c.border = BORDER
            c.alignment = Alignment(horizontal="center", vertical="center")
            widths[col] = max(widths.get(col, 10), len(str(name)) + 4)
        row += 1

        for data_row in rows:
            for col, value in enumerate(data_row, start=1):
                c = ws.cell(row=row, column=col, value=value)
                c.border = BORDER
                if isinstance(value, (int, float)):
                    c.alignment = Alignment(horizontal="right")
                widths[col] = max(widths.get(col, 10), len(str(value)) + 3)
            row += 1

        row += 2

    for col, width in widths.items():
        ws.column_dimensions[get_column_letter(col)].width = min(width, 42)

    ws.freeze_panes = "A7"

    path = Path(path)
    wb.save(path)
    return path