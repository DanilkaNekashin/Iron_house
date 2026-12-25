from app.ui.base_window import BaseMainWindow
from app.ui.client.bookings_page import BookingsPage
from app.ui.client.history_page import ClientPaymentsPage, VisitsPage
from app.ui.client.membership_page import MembershipPage
from app.ui.client.personal_page import PersonalPage
from app.ui.client.profile_page import ClientProfilePage
from app.ui.client.schedule_page import ClientSchedulePage


class ClientWindow(BaseMainWindow):
    def add_pages(self):
        self.add_page("Мой абонемент", MembershipPage(self.user))
        self.add_page("Расписание занятий", ClientSchedulePage(self.user))
        self.add_page("Мои записи", BookingsPage(self.user))
        self.add_page("Персональные тренировки", PersonalPage(self.user))
        self.add_page("История посещений", VisitsPage(self.user))
        self.add_page("Оплаты", ClientPaymentsPage(self.user))
        self.add_page("Профиль", ClientProfilePage(self.user))