from app.ui.admin.section_page import SectionPage
from app.ui.admin.staff_page import StaffPage
from app.ui.base_window import BaseMainWindow
from app.ui.trainer.clients_page import TrainerClientsPage
from app.ui.trainer.profile_page import TrainerProfilePage
from app.ui.trainer.schedule_page import TrainerSchedulePage
from app.ui.trainer.slots_page import SlotsPage
from app.ui.trainer.stats_page import TrainerStatsPage


class TrainerWindow(BaseMainWindow):
    def add_pages(self):
        self.add_page("Моё расписание", TrainerSchedulePage(self.user))
        if not self.user.is_head_trainer:
            self.add_page("Свободные слоты", SlotsPage(self.user))
        self.add_page("Мои клиенты", TrainerClientsPage(self.user))
        self.add_page("Статистика", TrainerStatsPage(self.user))
        if self.user.is_head_trainer:
            self.add_page("Секция ТА", SectionPage(self.user))
            self.add_page("Тренеры", StaffPage(self.user))
        self.add_page("Профиль", TrainerProfilePage(self.user))