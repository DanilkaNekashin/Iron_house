import sys
from pathlib import Path

# --- Палитра ---
BG = "#212121"            # фон
SURFACE_LG = "#47241F"    # большая подложка (меню)
SURFACE_SM = "#50483F"    # малая подложка (карточки, шапка таблиц)
TEXT = "#EDD0AA"          # основной текст
ACCENT = "#861C1C"        # акцент, логотип

# --- Производные ---
BORDER = "#3A3A3A"
BORDER_SOFT = "#2F2F2F"
ROW_ALT = "#272727"
FIELD = "#2A2A2A"
FIELD_FOCUS = "#332F2A"
PANEL = "#2D2827"
LINE = "#4D3D39"
GLOW = "#E0755F"
TEXT_MUTED = "#C1AE9B"
TEXT_HINT = "#AF9D8B"
TEXT_DISABLED = "#6B6156"
MENU_HOVER = "#5A2E28"
ROW_SELECTED = "#52332D"
STATUS_COLORS = {
    "ok": ("#233D33", "#A2DFBB"),
    "pending": ("#483620", "#FFD48C"),
    "bad": ("#492829", "#FFADA5"),
    "off": ("#393739", "#D0C8C6"),
}
ACCENT_HOVER = "#9E2222"
ACCENT_PRESSED = "#6E1616"
SURFACE_SM_HOVER = "#5E564C"

SUCCESS_BG, SUCCESS_FG = "#2E3A22", "#A3B87C"
WARNING_BG, WARNING_FG = "#3D3320", "#C99A3E"
DANGER_BG, DANGER_FG = "#3D2320", "#CE6A5C"


def resource_path(name: str) -> str:
    """Путь к файлу ресурсов — работает и в разработке, и в собранном exe."""
    if hasattr(sys, "_MEIPASS"):
        # IronHouse.spec кладёт ресурсы в app/resources внутри сборки
        base = Path(sys._MEIPASS) / "app"
    else:
        base = Path(__file__).resolve().parent.parent
    return str(base / "resources" / name)


def icon(name: str) -> str:
    """Путь к иконке в формате, понятном таблицам стилей Qt."""
    return resource_path(f"icons/{name}").replace("\\", "/")


CAL_ICON = icon("calendar.svg")
UP_ICON = icon("arrow_up.svg")
DOWN_ICON = icon("arrow_down.svg")

QSS = f"""
QWidget {{
    background-color: {BG};
    color: {TEXT};
    font-family: "Segoe UI", "Inter", sans-serif;
    font-size: 13px;
}}

QLabel {{ background: transparent; }}
QLabel[muted="true"] {{ color: {TEXT_MUTED}; }}
QLabel[hint="true"]  {{ color: {TEXT_HINT}; font-size: 12px; }}
QLabel[h1="true"] {{ font-size: 21px; font-weight: 600; }}
QLabel[h2="true"] {{ font-size: 15px; font-weight: 600; }}
QLabel[error="true"] {{ color: {DANGER_FG}; }}

/* --- Поля ввода --- */
QLineEdit, QTextEdit, QPlainTextEdit,
QSpinBox, QDoubleSpinBox, QDateEdit, QDateTimeEdit, QTimeEdit {{
    background-color: {FIELD};
    border: 1px solid {BORDER};
    border-radius: 6px;
    padding: 6px 9px;
    selection-background-color: {ACCENT};
    selection-color: {TEXT};
}}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus,
QSpinBox:focus, QDoubleSpinBox:focus, QDateEdit:focus, QDateTimeEdit:focus, QTimeEdit:focus {{
    border: 1px solid {GLOW};
    background-color: {FIELD_FOCUS};
}}
QLineEdit:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled,
QDateEdit:disabled, QComboBox:disabled {{
    color: {TEXT_DISABLED};
    background-color: {BORDER_SOFT};
}}
QLineEdit::placeholder {{ color: {TEXT_HINT}; }}

/* --- Стрелки числовых полей --- */
QSpinBox, QDoubleSpinBox, QTimeEdit {{
    padding-right: 24px;
}}
QSpinBox::up-button, QDoubleSpinBox::up-button, QTimeEdit::up-button {{
    subcontrol-origin: border;
    subcontrol-position: top right;
    width: 22px; height: 15px;
    margin: 2px 2px 0 0;
    border: none; border-radius: 3px;
    background: transparent;
}}
QSpinBox::down-button, QDoubleSpinBox::down-button, QTimeEdit::down-button {{
    subcontrol-origin: border;
    subcontrol-position: bottom right;
    width: 22px; height: 15px;
    margin: 0 2px 2px 0;
    border: none; border-radius: 3px;
    background: transparent;
}}
QSpinBox::up-button:hover, QDoubleSpinBox::up-button:hover,
QTimeEdit::up-button:hover, QSpinBox::down-button:hover,
QDoubleSpinBox::down-button:hover, QTimeEdit::down-button:hover {{
    background: {SURFACE_SM};
}}
QSpinBox::up-button:pressed, QDoubleSpinBox::up-button:pressed,
QTimeEdit::up-button:pressed, QSpinBox::down-button:pressed,
QDoubleSpinBox::down-button:pressed, QTimeEdit::down-button:pressed {{
    background: {ACCENT};
}}
QSpinBox::up-arrow, QDoubleSpinBox::up-arrow, QTimeEdit::up-arrow {{
    image: url({UP_ICON});
    width: 9px; height: 7px;
}}
QSpinBox::down-arrow, QDoubleSpinBox::down-arrow, QTimeEdit::down-arrow {{
    image: url({DOWN_ICON});
    width: 9px; height: 7px;
}}

/* --- Кнопка календаря --- */
QDateEdit, QDateTimeEdit {{
    padding-right: 30px;
}}
QDateEdit::drop-down, QDateTimeEdit::drop-down {{
    subcontrol-origin: padding;
    subcontrol-position: center right;
    width: 26px;
    margin: 3px;
    border: none;
    border-radius: 4px;
    background: transparent;
    image: url({CAL_ICON});
}}
QDateEdit::drop-down:hover, QDateTimeEdit::drop-down:hover {{
    background: {SURFACE_SM};
}}
QDateEdit::drop-down:pressed, QDateTimeEdit::drop-down:pressed {{
    background: {ACCENT};
}}
QDateEdit::up-button, QDateEdit::down-button,
QDateTimeEdit::up-button, QDateTimeEdit::down-button {{
    width: 0; height: 0; border: none;
}}

/* --- Выпадающий список --- */
QComboBox {{
    background-color: {FIELD};
    border: 1px solid {BORDER};
    border-radius: 6px;
    padding: 6px 9px;
    min-height: 20px;
}}
QComboBox:hover {{ border: 1px solid {SURFACE_SM}; }}
QComboBox:focus {{ border: 1px solid {GLOW}; background: {FIELD_FOCUS}; }}
QComboBox::drop-down {{ border: none; width: 24px; }}
QComboBox::down-arrow {{
    image: url({DOWN_ICON});
    width: 9px; height: 7px;
    margin-right: 8px;
}}
QComboBox QAbstractItemView {{
    background-color: {FIELD};
    border: 1px solid {BORDER};
    selection-background-color: {ACCENT};
    selection-color: {TEXT};
    outline: none;
    padding: 2px;
}}

/* --- Кнопки --- */
QPushButton {{
    background-color: transparent;
    color: {TEXT};
    border: 1px solid {SURFACE_SM};
    border-radius: 6px;
    padding: 7px 16px;
    min-height: 18px;
}}
QPushButton:hover  {{ background-color: {SURFACE_SM}; }}
QPushButton:pressed {{ background-color: {SURFACE_SM_HOVER}; }}
QPushButton:disabled {{ color: {TEXT_DISABLED}; border-color: {BORDER}; }}

QPushButton[primary="true"] {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
        stop:0 {ACCENT_HOVER}, stop:1 {ACCENT});
    color: #FFF0DF;
    border: 1px solid #AC3D32;
    font-weight: 600;
}}
QPushButton[primary="true"]:hover   {{ background-color: {ACCENT_HOVER}; border-color: {ACCENT_HOVER}; }}
QPushButton[primary="true"]:pressed {{ background-color: {ACCENT_PRESSED}; }}
QPushButton[primary="true"]:disabled {{
    background-color: {BORDER_SOFT}; border-color: {BORDER}; color: {TEXT_DISABLED};
}}

QPushButton[flat="true"] {{ border: none; padding: 6px 10px; }}
QPushButton[flat="true"]:hover {{ background-color: {SURFACE_SM}; }}

/* --- Таблицы --- */
QTableWidget, QTableView, QTreeView {{
    background-color: {BG};
    alternate-background-color: {ROW_ALT};
    border: 1px solid {BORDER};
    border-radius: 8px;
    gridline-color: {BORDER_SOFT};
    selection-background-color: {ROW_SELECTED};
    selection-color: {TEXT};
    outline: none;
}}
QTableWidget::item, QTableView::item {{ padding: 7px 8px; border: none; }}
QTableWidget::item:hover:!selected {{ background-color: #392F2C; }}
QTableWidget::item:selected, QTableView::item:selected {{
    background-color: {ROW_SELECTED};
    color: {TEXT};
}}
QHeaderView {{ background-color: {PANEL}; }}
QHeaderView::section {{
    background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
        stop:0 #403632, stop:1 #362F2C);
    color: {TEXT};
    padding: 8px 8px;
    border: none;
    border-right: 1px solid {BORDER_SOFT};
    font-weight: 600;
}}
QHeaderView::section:last {{ border-right: none; }}
QTableCornerButton::section {{ background-color: {SURFACE_SM}; border: none; }}

/* --- Шапка и карточки --- */
QFrame#header {{
    background-color: #201D1C;
    border-bottom: 1px solid {LINE};
}}
QLabel#wordmark {{
    color: {TEXT}; font-size: 17px; font-weight: 700; letter-spacing: 2px;
}}
QLabel#identity {{ font-size: 14px; font-weight: 600; }}
QLabel#role {{ font-size: 12px; color: {TEXT_MUTED}; }}
QLabel#avatar {{
    border-radius: 18px; border: 1px solid #854234;
    color: {TEXT}; background-color: {SURFACE_LG};
    font-size: 13px; font-weight: bold;
}}
QPushButton#motion {{ padding: 5px 10px; font-size: 12px; }}
QPushButton#motion:checked {{
    background-color: {SURFACE_LG}; border-color: #8D483D;
}}
QPushButton#motion:!checked {{ color: {TEXT_MUTED}; }}
QFrame#metric {{
    border: 1px solid {LINE}; border-radius: 10px;
    background: qlineargradient(x1:0,y1:0,x2:1,y2:1,
        stop:0 #372D29, stop:1 {PANEL});
}}
QFrame#metric:hover {{ border-color: #88564B; }}
QFrame#metric QLabel[muted="true"] {{ font-size: 13px; }}
QLabel#metricValue {{ font-size: 21px; font-weight: 600; }}
QLabel#metricSmall {{ font-size: 16px; font-weight: 600; }}
QLabel#loginHeading {{ font-size: 23px; font-weight: 600; }}
QWidget#login QLineEdit {{ font-size: 14px; padding: 8px 12px; }}
QWidget#login QLabel[hint="true"] {{ font-size: 13px; color: {TEXT}; }}
QPushButton#signIn {{ font-size: 15px; min-height: 26px; }}
QPushButton#chartMode {{ font-size: 12px; padding: 3px 12px; }}
QPushButton:focus {{ border-color: {TEXT_MUTED}; }}
/* --- Боковое меню --- */
QListWidget[nav="true"] {{
    background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
        stop:0 {SURFACE_LG}, stop:0.65 #321E1C, stop:1 #271D1C);
    border: none; border-radius: 0; outline: none;
    font-size: 14px; padding: 10px 8px;
}}
QListWidget[nav="true"]::item {{
    padding: 12px 9px;
    margin: 2px;
    color: {TEXT};
    border-radius: 7px;
}}
QListWidget[nav="true"]::item:hover {{ background-color: {MENU_HOVER}; }}
QListWidget[nav="true"]::item:selected {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
        stop:0 {ACCENT_HOVER}, stop:1 {ACCENT_PRESSED});
    color: #FFF1DB;
}}
QFrame#marker {{ background-color: {TEXT}; border-radius: 1px; }}

QListWidget {{
    background-color: {FIELD};
    border: 1px solid {BORDER};
    border-radius: 6px;
    outline: none;
}}
QListWidget::item {{ padding: 6px 8px; }}
QListWidget::item:selected {{ background-color: {ACCENT}; color: {TEXT}; }}

/* --- Группы, вкладки --- */
QGroupBox {{
    border: 1px solid {BORDER};
    border-radius: 8px;
    margin-top: 14px;
    padding-top: 10px;
    font-weight: 600;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: {TEXT_MUTED};
}}

QTabWidget::pane {{ border: none; border-top: 1px solid {BORDER}; top: -1px; }}
QTabBar {{ background: transparent; }}
QTabBar::tab {{
    background: transparent;
    color: {TEXT_MUTED};
    padding: 8px 18px;
    border: none;
    border-bottom: 2px solid transparent;
}}
QTabBar::tab:hover {{ color: #FFE3C6; background: {PANEL}; }}
QTabBar::tab:selected {{ color: #FFE3C6; border-bottom: 2px solid {GLOW}; }}

/* --- Флажки --- */
QCheckBox, QRadioButton {{ spacing: 8px; background: transparent; }}
QCheckBox::indicator, QRadioButton::indicator {{
    width: 16px; height: 16px;
    border: 1px solid {SURFACE_SM};
    background: {FIELD};
}}
QCheckBox::indicator {{ border-radius: 4px; }}
QRadioButton::indicator {{ border-radius: 8px; }}
QCheckBox::indicator:checked, QRadioButton::indicator:checked {{
    background-color: {ACCENT};
    border: 1px solid {ACCENT};
}}
QCheckBox::indicator:hover, QRadioButton::indicator:hover {{ border-color: {ACCENT}; }}

/* --- Полосы прокрутки --- */
QScrollBar:vertical {{ background: {BG}; width: 8px; margin: 0; }}
QScrollBar:horizontal {{ background: {BG}; height: 8px; margin: 0; }}
QScrollBar::handle:vertical, QScrollBar::handle:horizontal {{
    background: {SURFACE_SM};
    border-radius: 4px;
    min-height: 30px; min-width: 30px;
}}
QScrollBar::handle:hover {{ background: {SURFACE_SM_HOVER}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}

/* --- Диалоги и сообщения --- */
QDialog, QMessageBox, QInputDialog {{ background-color: {BG}; }}
QMessageBox QLabel {{ color: {TEXT}; }}
QDialogButtonBox QPushButton {{ min-width: 88px; }}

/* --- Календарь --- */
QCalendarWidget {{
    background-color: {FIELD};
    min-width: 320px;
    min-height: 260px;
}}
QCalendarWidget QWidget {{
    alternate-background-color: {ROW_ALT};
}}
QCalendarWidget QTableView {{
    background-color: {FIELD};
    selection-background-color: {ACCENT};
    selection-color: {TEXT};
    outline: none;
}}
QCalendarWidget QAbstractItemView:enabled {{
    background-color: {FIELD};
    color: {TEXT};
    selection-background-color: {ACCENT};
    selection-color: {TEXT};
    font-size: 13px;
}}
QCalendarWidget QAbstractItemView::item {{
    padding: 0px;
    min-width: 34px;
}}
QCalendarWidget QAbstractItemView:disabled {{
    color: {TEXT_DISABLED};
}}
QCalendarWidget QWidget#qt_calendar_navigationbar {{
    background-color: {SURFACE_LG};
    min-height: 34px;
}}
QCalendarWidget QToolButton {{
    background: transparent;
    color: {TEXT};
    border: none;
    padding: 5px 10px;
    font-size: 13px;
}}
QCalendarWidget QToolButton:hover {{ background-color: {MENU_HOVER}; }}
QCalendarWidget QToolButton::menu-indicator {{ image: none; }}
QCalendarWidget QMenu {{ background-color: {FIELD}; color: {TEXT}; }}
QCalendarWidget QSpinBox {{
    background-color: {FIELD};
    color: {TEXT};
    min-width: 70px;
}}

/* --- Меню, подсказки, статус --- */
QMenu {{ background-color: {FIELD}; border: 1px solid {BORDER}; padding: 4px; }}
QMenu::item {{ padding: 6px 22px; border-radius: 4px; }}
QMenu::item:selected {{ background-color: {ACCENT}; }}

QToolTip {{
    background-color: {SURFACE_SM};
    color: {TEXT};
    border: 1px solid {BORDER};
    padding: 5px 8px;
    border-radius: 4px;
}}

QStatusBar {{ background-color: {BG}; color: {TEXT_HINT}; border-top: 1px solid {BORDER}; }}
QStatusBar::item {{ border: none; }}

QProgressBar {{
    background-color: {FIELD}; border: 1px solid {BORDER};
    border-radius: 6px; text-align: center; height: 16px;
}}
QProgressBar::chunk {{ background-color: {ACCENT}; border-radius: 5px; }}

QSplitter::handle {{ background-color: {BORDER}; }}
QFrame[line="true"] {{ background-color: {BORDER}; max-height: 1px; border: none; }}
"""


COMPACT_QSS = """
QListWidget[nav="true"] { font-size: 13px; padding: 6px 4px; }
QListWidget[nav="true"]::item { padding: 7px 6px; margin: 1px; }
QPushButton { padding: 5px 8px; }
QPushButton::menu-indicator { subcontrol-position: right center; }
QPushButton[primary="true"]:open { background-color: #6E1616; }
QTabBar::tab { padding: 6px 11px; }
QHeaderView::section { padding: 6px 5px; }
QTableWidget::item { padding: 4px 5px; }
QLabel[h1="true"] { font-size: 18px; }
QLabel#metricValue { font-size: 18px; }
QLabel#identity { font-size: 13px; }
QLabel#wordmark { letter-spacing: 1px; }
"""


def badge_style(kind: str) -> str:
    """Стиль для QLabel-бейджа: success | warning | danger | neutral."""
    palette = {
        "success": (SUCCESS_BG, SUCCESS_FG),
        "warning": (WARNING_BG, WARNING_FG),
        "danger": (DANGER_BG, DANGER_FG),
        "neutral": (SURFACE_SM, TEXT_MUTED),
    }
    bg, fg = palette.get(kind, palette["neutral"])
    return (
        f"background-color: {bg}; color: {fg};"
        f" border-radius: 4px; padding: 2px 9px; font-size: 12px;"
    )
