from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QWidget

from app.ui.admin.audit_page import AuditPage
from app.ui.admin.catalogs_page import CatalogsPage
from app.ui.admin.checkin_page import CheckInPage
from app.ui.admin.memberships_page import MembershipsPage
from app.ui.admin.payments_page import PaymentsPage
from app.ui.admin.schedule_page import SchedulePage
from app.ui.admin.section_page import SectionPage
from app.ui.admin.staff_page import StaffPage
from app.ui.admin.users_page import UsersPage
from app.ui.base_window import BaseMainWindow
from app.ui.theme import TEXT_HINT
from app.ui.admin.template_page import TemplatePage
from app.ui.admin.reports_page import ReportsPage

def _stub(text: str) -> QWidget:
    label = QLabel(text)
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    label.setStyleSheet(f"color: {TEXT_HINT}; font-size: 16px;")
    return label


class AdminWindow(BaseMainWindow):
    def add_pages(self):
        self.add_page("Пользователи", UsersPage(self.user))
        self.add_page("Тренеры", StaffPage(self.user))
        self.add_page("Абонементы", MembershipsPage(self.user))
        self.add_page("Регистрация прихода", CheckInPage(self.user))
        self.add_page("Расписание", SchedulePage(self.user))
        self.add_page("Конструктор расписания", TemplatePage(self.user))
        self.add_page("Секция ТА", SectionPage(self.user))
        self.add_page("Оплаты", PaymentsPage(self.user))
        self.add_page("Справочники", CatalogsPage(self.user))
        self.add_page("Отчёты", ReportsPage(self.user))
        self.add_page("Журнал действий", AuditPage(self.user))
