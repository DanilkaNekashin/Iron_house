import sys
import traceback

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.config import APP_NAME
from app.services.auth import CurrentUser
from app.ui.admin.admin_window import AdminWindow
from app.ui.client.client_window import ClientWindow
from app.ui.login_window import LoginWindow
from app.ui.theme import QSS, resource_path
from app.ui.trainer.trainer_window import TrainerWindow
from app.ui.widgets import show_error

WINDOWS = {
    "admin": AdminWindow,
    "trainer": TrainerWindow,
    "client": ClientWindow,
}


def show_unexpected_error(exc_type, exc_value, exc_tb):
    """Показывает ошибку вместо аварийного завершения.

    Сюда попадает всё, что не перехвачено как ServiceError: транзакция
    к этому моменту уже откачена, поэтому данные не повреждены.
    """
    traceback.print_exception(exc_type, exc_value, exc_tb)

    if issubclass(exc_type, IntegrityError):
        text = "Операция нарушает ограничение целостности базы данных."
    elif issubclass(exc_type, SQLAlchemyError):
        text = "Не удалось обратиться к базе данных."
    else:
        text = "Непредвиденная ошибка."

    detail = str(exc_value).strip().split("\n")[0][:200]
    show_error(
        None, "Ошибка",
        f"{text}\nДанные не изменены.\n\n{exc_type.__name__}: {detail}",
    )


class Application:
    def __init__(self):
        self.app = QApplication(sys.argv)
        sys.excepthook = show_unexpected_error
        self.app.setApplicationName(APP_NAME)
        self.app.setStyle("Fusion")
        self.app.setStyleSheet(QSS)

        icon_path = resource_path("logo.png")
        self.app.setWindowIcon(QIcon(icon_path))

        self.login_window = LoginWindow()
        self.main_window = None
        self.login_window.logged_in.connect(self.on_logged_in)

    def on_logged_in(self, user: CurrentUser):
        window_class = WINDOWS[user.role]
        self.main_window = window_class(user)
        self.main_window.logged_out.connect(self.on_logged_out)
        self.main_window.show()
        self.login_window.hide()

    def on_logged_out(self):
        self.main_window = None
        self.login_window.login_input.clear()
        self.login_window.password_input.clear()
        self.login_window.error_label.clear()
        self.login_window.show()

    def run(self) -> int:
        self.login_window.show()
        return self.app.exec()


if __name__ == "__main__":
    sys.exit(Application().run())