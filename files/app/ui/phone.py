import re

from PySide6.QtCore import Qt
from PySide6.QtGui import QValidator
from PySide6.QtWidgets import QLineEdit


def digits_only(text: str) -> str:
    """Оставляет только цифры, приводя 8 и 7 в начале к единому виду."""
    d = re.sub(r"\D", "", text)
    if d.startswith("8"):
        d = "7" + d[1:]
    elif d and not d.startswith("7"):
        d = "7" + d
    return d[:11]


def format_phone(text: str) -> str:
    """+7 922 621-71-13"""
    d = digits_only(text)
    if not d:
        return ""
    out = "+7"
    if len(d) > 1:
        out += " " + d[1:4]
    if len(d) > 4:
        out += " " + d[4:7]
    if len(d) > 7:
        out += "-" + d[7:9]
    if len(d) > 9:
        out += "-" + d[9:11]
    return out


class PhoneValidator(QValidator):
    """Пропускает только цифры и сам расставляет разделители."""

    def validate(self, text: str, pos: int):
        if not text.strip():
            return QValidator.State.Acceptable, "", 0

        formatted = format_phone(text)
        digits = len(digits_only(text))

        # курсор ставим в конец введённой части
        new_pos = len(formatted)

        state = (
            QValidator.State.Acceptable if digits == 11
            else QValidator.State.Intermediate
        )
        return state, formatted, new_pos

    def fixup(self, text: str) -> str:
        return format_phone(text)


class PhoneEdit(QLineEdit):
    """Поле ввода телефона с автоматическим форматированием."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setValidator(PhoneValidator())
        self.setPlaceholderText("+7 900 000-00-00")
        self.setMaxLength(18)

    def setText(self, text: str) -> None:
        super().setText(format_phone(text) if text else "")

    def phone(self) -> str:
        """Значение для сохранения в базу, либо пустая строка."""
        return self.text() if len(digits_only(self.text())) == 11 else ""

    def is_valid(self) -> bool:
        """Пустое поле считается допустимым — телефон не обязателен."""
        d = digits_only(self.text())
        return len(d) in (0, 11)