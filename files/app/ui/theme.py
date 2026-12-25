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
TEXT_MUTED = "#A79781"
TEXT_HINT = "#8A7C69"
TEXT_DISABLED = "#6B6156"
MENU_HOVER = "#5A2E28"
ROW_SELECTED = "#3A2A26"
ACCENT_HOVER = "#9E2222"
ACCENT_PRESSED = "#6E1616"
SURFACE_SM_HOVER = "#5E564C"

SUCCESS_BG, SUCCESS_FG = "#2E3A22", "#A3B87C"
WARNING_BG, WARNING_FG = "#3D3320", "#C99A3E"
DANGER_BG, DANGER_FG = "#3D2320", "#CE6A5C"


def resource_path(name: str) -> str:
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
QLabel[h1="true"] {{ font-size: 19px; font-weight: 600; }}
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
QSpinBox:focus, QDoubleSpinBox:focus, QDateEdit:focus, QDateTimeEdit:focus {{
    border: 1px solid {ACCENT};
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
QComboBox:focus {{ border: 1px solid {ACCENT}; }}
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
    background-color: {ACCENT};
    border: 1px solid {ACCENT};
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
QTableWidget::item:selected, QTableView::item:selected {{
    background-color: {ROW_SELECTED};
    color: {TEXT};
}}
QHeaderView {{ background-color: {SURFACE_SM}; }}
QHeaderView::section {{
    background-color: {SURFACE_SM};
    color: {TEXT};
    padding: 8px 8px;
    border: none;
    border-right: 1px solid {BORDER_SOFT};
    font-weight: 600;
}}
QHeaderView::section:last {{ border-right: none; }}
QTableCornerButton::section {{ background-color: {SURFACE_SM}; border: none; }}

/* --- Боковое меню --- */
QListWidget[nav="true"] {{
    background-color: {SURFACE_LG};
    border: none;
    outline: none;
    font-size: 14px;
}}
QListWidget[nav="true"]::item {{
    padding: 11px 16px;
    border-left: 3px solid transparent;
    color: {TEXT};
}}
QListWidget[nav="true"]::item:hover {{ background-color: {MENU_HOVER}; }}
QListWidget[nav="true"]::item:selected {{
    background-color: {ACCENT};
    border-left: 3px solid {TEXT};
}}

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
QTabBar::tab:hover {{ color: {TEXT}; }}
QTabBar::tab:selected {{ color: {TEXT}; border-bottom: 2px solid {ACCENT}; }}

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
QScrollBar:vertical {{ background: {BG}; width: 11px; margin: 0; }}
QScrollBar:horizontal {{ background: {BG}; height: 11px; margin: 0; }}
QScrollBar::handle:vertical, QScrollBar::handle:horizontal {{
    background: {SURFACE_SM};
    border-radius: 5px;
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
