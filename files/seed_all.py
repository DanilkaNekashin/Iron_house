"""Учебные данные за последние 365 дней для пустой локальной базы IRON HOUSE."""

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, time, timedelta
from random import Random

from app.core.constants import (
    ACTIVE_TRAINING_STATUSES, CANCEL_GROUP_HOURS, CANCEL_PERSONAL_HOURS,
    PERSONAL_DURATION_MINUTES, PERSONAL_SLOT_CAPACITY,
)
from app.core.security import hash_password
from app.db import models as db
from app.db.session import engine
from app.services.section import PART_HOURS
from app.services.trainer import PERSONAL_PAYMENT_METHOD

DAY = timedelta(days=1)
SEED = 26122026
# Только планы, без будущих оплат, отметок и списаний.
PLAN_DAYS = 14

HALLS = [
    ("Групповой зал", 30, True),
    ("Тренажёрный зал", None, False),
]

MEMBERSHIP_TYPES = [
    ("Безлимит 1 месяц", "unlimited", 30, None, "3000"),
    ("Безлимит 3 месяца", "unlimited", 90, None, "8000"),
    ("Безлимит 6 месяцев", "unlimited", 180, None, "14000"),
    ("Безлимит 12 месяцев", "unlimited", 365, None, "24000"),
    ("Разовое посещение", "visits", None, 1, "500"),
    ("12 посещений", "visits", None, 12, "5000"),
    ("Секция ТА", "unlimited", 365, None, "0"),
]

# ------------------------------------------------------- разрядные нормативы

RANKS = ["МСМК", "МС", "КМС", "I", "II", "III"]

MEN = {
    "55":   [260, 200, 155, 135, 120, 105],
    "60":   [275, 230, 180, 165, 145, 125],
    "65":   [300, 250, 195, 175, 155, 135],
    "70":   [315, 265, 210, 190, 165, 140],
    "75":   [335, 285, 225, 200, 175, 155],
    "85":   [355, 305, 235, 215, 190, 165],
    "95":   [370, 315, 250, 230, 200, 175],
    "110":  [400, 340, 275, 245, 225, 200],
    "110+": [410, 350, 280, 255, 230, 205],
}

WOMEN = {
    "45":  [155, 120, 100,  90,  80,  70],
    "49":  [170, 130, 105, 100,  87,  77],
    "53":  [185, 145, 115, 105,  95,  85],
    "57":  [195, 155, 120, 110, 100,  90],
    "61":  [210, 160, 130, 120, 110,  95],
    "69":  [225, 170, 140, 130, 115, 105],
    "77":  [230, 185, 150, 140, 125, 115],
    "86":  [240, 195, 165, 150, 135, 125],
    "86+": [250, 200, 175, 160, 140, 130],
}

# Логин, ФИО, год рождения, направление, стаж, ставка, дата найма, описание.
STAFF = [
    ("coach", "Баженов Евгений Алексеевич", 1964, "Тяжёлая атлетика",
     40, None, date(2020, 9, 10),
     "Руководит секцией и готовит спортсменов к соревнованиям."),
    ("kornev", "Корнев Тимофей Андреевич", 1990, "Силовая подготовка",
     15, 1500, date(2020, 9, 1),
     "Ставит технику базовых упражнений и составляет силовые программы."),
    ("orlova", "Орлова Мария Андреевна", 1995, "Пилатес, растяжка, йога",
     6, 1300, date(2023, 3, 15),
     "Ведёт группы по развитию гибкости и укреплению мышц спины."),
    ("belov", "Белов Антон Игоревич", 1997, "Функциональный тренинг, TRX",
     4, 1200, date(2024, 6, 1),
     "Проводит круговые тренировки и занятия с петлями TRX."),
    ("mironova", "Миронова Дарья Олеговна", 1993, "Танцы, зумба, латина",
     9, 1100, date(2024, 10, 7),
     "Ведёт танцевальные группы для начинающих и продолжающих."),
]

BASE_CLIENTS = [
    ("ivanov", "Иванов", "Алексей", "Дмитриевич"),
    ("petrova", "Петрова", "Елена", "Сергеевна"),
    ("sokolov", "Соколов", "Дмитрий", "Владимирович"),
    ("kuznetsova", "Кузнецова", "Ольга", "Ивановна"),
    ("morozov", "Морозов", "Павел", "Андреевич"),
]

# Фамилия используется один раз, независимо от пола клиента.
FAMILIES = """
Абрамов Авдеев Агапов Аксёнов Александров Алексеев Алёхин Андреев
Анисимов Антонов Артамонов Архипов Афанасьев Бабушкин Баранов Беляков
Беляев Бессонов Бирюков Богданов Болдырев Борисов Бородин Брагин
Булатов Быков Вавилов Васильев Веденин Верещагин Вершинин Веселов
Виноградов Власов Волков Воробьёв Воронов Воронцов Высотин Галкин
Герасимов Глебов Головин Голубев Горбачёв Гордеев Горшков Грачёв
Григорьев Громов Губанов Гусев Давыдов Данилов Демидов Денисов
Дмитриев Добрынин Дорофеев Дроздов Дубинин Евдокимов Егоров Елисеев
Емельянов Ермаков Ершов Ефимов Жданов Жуков Завьялов Зайцев
Захаров Зимин Зиновьев Зорин Зуев Игнатов Ильин Исаев
Казаков Калашников Калинин Камышев Карпов Касаткин Киреев Кириллов
Киселёв Князев Ковалёв Козлов Колесников Комаров Кондратьев Коновалов
Королёв Котов Кравцов Краснов Круглов Крылов Кудрявцев Куликов
Куприянов Лапин Ларионов Лебедев Левин Логинов Лосев Лукин
Макаров Максимов Малышев Марков Мартынов Маслов Матвеев Медведев
Мельников Минин Мясников Михайлов Моисеев Молчанов Муравьёв Назаров
Наумов Некрасов Никитин Никифоров Николаев Новиков Носов Овчинников
Одинцов Озеров Осипов Павлов Панов Панфилов Пахомов Пестов
Платонов Поляков Пономарёв Попов Потапов Прохоров Романов Рубцов
Руднев Рыбаков Рябов Савельев Самойлов Самсонов Сафонов Селезнёв
Семёнов Сергеев Сидоров Силин Смирнов Соболев Соловьёв Сорокин
Степанов Субботин Суворов Суханов Тарасов Терентьев Титов Тихонов
Трофимов Уваров Устинов Фадеев Фёдоров Федотов Филатов Филиппов
Фомин Фролов Харитонов Хохлов Цветков Чернов Чернышёв Чистяков
Шаров Шестаков Широков Шубин Щербаков Юдин Яковлев Яшин
Аверин Блинов Буров Вишняков Воронин Гаврилов Горин Данилин
Журавлёв Ерёмин Зубов Климов Кислов Колосов Костин Кочетов
Кузьмин Лазарев Лыков Майоров Мартов Малыгин Мишин Нагаев
Остров Пантелеев Панкратов Пирогов Раков Ромашов Русаков Сазонов
Савин Сахаров Синицын Скворцов Сомов Столяров Таранин Третьяков
Туманов Фокин Чесноков Шаповалов Шумов Щукин Юрьев Якушев
""".split()

FIRST_M = [
    "Александр", "Андрей", "Артём", "Владимир", "Григорий", "Денис",
    "Дмитрий", "Егор", "Илья", "Кирилл", "Максим", "Михаил",
    "Вадим", "Семён", "Даниил", "Лев", "Артур", "Матвей",
    "Никита", "Роман", "Сергей", "Тимур",
]
FIRST_F = [
    "Алина", "Анна", "Валерия", "Виктория", "Дарья", "Екатерина",
    "Ксения", "Мария", "Наталья", "Ольга", "Полина", "Светлана",
    "Ирина", "Вера", "Евгения", "Анастасия", "Кира", "Елизавета",
    "София", "Татьяна", "Юлия",
]
MID_M = [
    "Александрович", "Андреевич", "Викторович", "Дмитриевич",
    "Игоревич", "Николаевич", "Павлович", "Сергеевич",
]
MID_F = [
    "Александровна", "Андреевна", "Викторовна", "Дмитриевна",
    "Игоревна", "Николаевна", "Павловна", "Сергеевна",
]

TRANSLIT = str.maketrans({
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e",
    "ж": "zh", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m",
    "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
    "ф": "f", "х": "h", "ц": "c", "ч": "ch", "ш": "sh", "щ": "sch",
    "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya",
})


def translit(value: str) -> str:
    return value.lower().translate(TRANSLIT)

# Вид занятия: вместимость и относительный спрос.
CLASSES = {
    "Пилатес": (16, 1.1), "Растяжка": (18, 1.0),
    "Танцы": (16, .8), "Функциональный тренинг": (18, 1.2),
    "TRX": (12, .9), "Йога": (18, 1.1), "Зумба": (16, .85),
    "Латина": (14, .65), "Кардио": (16, .95),
}
# Строка — день недели, начиная с понедельника. Время, тренер, вид.
WEEK = (
    ((8, "orlova", "Йога"), (18, "belov", "Функциональный тренинг"),
     (20, "mironova", "Зумба")),
    ((9, "belov", "TRX"), (18, "orlova", "Пилатес"),
     (20, "kornev", "Функциональный тренинг")),
    ((8, "kornev", "Кардио"), (18, "mironova", "Танцы"),
     (20, "orlova", "Растяжка")),
    ((9, "orlova", "Пилатес"), (18, "belov", "TRX"),
     (20, "mironova", "Латина")),
    ((8, "belov", "Кардио"), (18, "kornev", "Функциональный тренинг"),
     (20, "orlova", "Йога")),
    ((10, "orlova", "Растяжка"), (12, "coach", "Функциональный тренинг"),
     (16, "mironova", "Зумба")),
    ((11, "mironova", "Танцы"), (15, "belov", "TRX")),
)
# Дни отдыха и часы персональных тренировок.
SLOTS = {
    "kornev": ({3, 6}, (10, 13, 17)),
    "belov": ({2, 5}, (11, 15, 19)),
    "orlova": ({2, 6}, (11, 16)),
    "mironova": ({1, 4}, (13, 16)),
}
SEASON = (1.10, 1.08, 1.07, 1.0, .89, .78, .70, .82, 1.13, 1.09, 1, .93)
TRAFFIC = (1.15, 1.04, 1.11, 1.02, .97, .87, .65)


def at(day, hour, minute=0):
    return datetime.combine(day, time(hour, minute))


def demand(day):
    if (day.month, day.day) in ((1, 1), (12, 31)):
        return 0
    holiday = .5 if day.month == 1 and day.day <= 7 else 1
    return SEASON[day.month - 1] * TRAFFIC[day.weekday()] * holiday


class Demo:
    """Сначала строим историю в памяти, затем загружаем целиком."""

    def __init__(self, today):
        self.today = today
        self.start = today - 364 * DAY
        self.cutoff = at(today, 0) - timedelta(seconds=1)
        self.rng = Random(SEED)
        self.rows = defaultdict(list)
        self.coaches = {}
        self.templates = defaultdict(list)
        self.groups = defaultdict(list)
        self.slots = defaultdict(list)
        self.occupied = defaultdict(int)
        self.phones = self.rng.sample(range(1000000, 9999999), 500)

    def add(self, model, **fields):
        rows = self.rows[model]
        obj = model(id=len(rows) + 1, **fields)
        rows.append(obj)
        return obj

    def log(self, when, actor, obj, details, action="create"):
        self.add(db.AuditLog, created_at=when, user_id=actor,
                 action=action, table_name=obj.__tablename__,
                 record_id=obj.id, details=details)

    def user(self, role, login, full_name, born, registered):
        last, first, middle = full_name.split()
        n = str(self.phones.pop())
        phone = f"+7 9{self.rng.randrange(10, 99)} {n[:3]}-{n[3:5]}-{n[5:]}"
        birth = date(born, self.rng.randint(1, 12), self.rng.randint(1, 28))
        return self.add(
            db.User, role=role, login=login, last_name=last, first_name=first,
            middle_name=middle, phone=phone, email=f"{login}@example.com",
            birth_date=birth, created_at=registered, is_active=True,
        )

    def catalogs(self):
        for name, seats, group in HALLS:
            self.add(db.Hall, name=name, capacity=seats, is_group=group)
        for name, kind, days, visits, price in MEMBERSHIP_TYPES:
            self.add(db.MembershipType, name=name, kind=kind,
                     duration_days=days, visits_total=visits,
                     price=int(price), is_active=True)
        for gender, table in (("male", MEN), ("female", WOMEN)):
            for i, (weight, levels) in enumerate(table.items()):
                for rank, total in zip(RANKS, levels, strict=True):
                    self.add(db.RankStandard, gender=gender,
                             weight_class=weight, rank_code=rank,
                             total_kg=total, sort_order=i)
        self.admin = self.user("admin", "admin", "Холопов Иван Владиславович",
                               1999, at(self.start, 6))
        for i, data in enumerate(STAFF):
            login, name, born, spec, years, price, hired, desc = data
            user = self.user("trainer", login, name, born,
                             at(self.start, 6, 10 + i))
            self.coaches[login] = self.add(
                db.TrainerProfile, user_id=user.id, specialization=spec,
                experience_years=years, description=desc, hired_at=hired,
                is_head=login == "coach", personal_price=price, club_share=40,
                salary=None if price else 130000,
                payment_type="per_session" if price else "salary",
            )
        kinds = {name: self.add(db.GroupType, name=name, duration_minutes=60)
                 for name in CLASSES}
        for weekday, sessions in enumerate(WEEK):
            for hour, login, name in sessions:
                item = self.add(
                    db.ScheduleTemplateItem, weekday=weekday,
                    start_time=time(hour), group_type_id=kinds[name].id,
                    trainer_id=self.coaches[login].id, hall_id=1,
                    capacity=CLASSES[name][0],
                )
                self.templates[weekday].append(item)


    def schedule(self):
        for i in range(365 + PLAN_DAYS):
            day = self.start + i * DAY
            if not demand(day):
                continue
            for item in self.templates[day.weekday()]:
                start = datetime.combine(day, item.start_time)
                if day >= self.today:
                    status = "planned"
                else:
                    cancelled = self.rng.random() < .023
                    status = "cancelled" if cancelled else "done"
                group = self.add(
                    db.GroupSession, group_type_id=item.group_type_id,
                    hall_id=item.hall_id, trainer_id=item.trainer_id,
                    capacity=item.capacity, kind="regular", status=status,
                    start_time=start, end_time=start + timedelta(hours=1),
                )
                self.groups[day].append(group)
            for login, (rest, hours) in SLOTS.items():
                if day.weekday() in rest:
                    continue
                coach = self.coaches[login]
                for hour in hours:
                    start = at(day, hour)
                    end = start + timedelta(minutes=PERSONAL_DURATION_MINUTES)
                    if any(g.trainer_id == coach.id and g.start_time < end
                           and g.end_time > start for g in self.groups[day]):
                        continue
                    if self.rng.random() < .13:
                        continue
                    slot = self.add(
                        db.TrainerSlot, trainer_id=coach.id, start_time=start,
                        end_time=end, capacity=PERSONAL_SLOT_CAPACITY,
                        is_booked=False,
                    )
                    self.slots[day].append(slot)

    def clients(self):
        r = self.rng
        identities = list(BASE_CLIENTS)
        families = FAMILIES.copy()
        r.shuffle(families)
        used = {(u.first_name, u.middle_name) for u in self.rows[db.User]}
        used.update((first, middle) for _, _, first, middle in identities)
        for i, family in enumerate(families):
            female = i % 2 == 0
            last = family + ("а" if female else "")
            first = r.choice(FIRST_F if female else FIRST_M)
            middle = r.choice(MID_F if female else MID_M)
            if (first, middle) in used:
                names = FIRST_F if female else FIRST_M
                mids = MID_F if female else MID_M
                first, middle = next(
                    (a, b) for b in mids for a in names if (a, b) not in used
                )
            used.add((first, middle))
            identities.append((translit(last), last, first, middle))

        # Первые клиенты приходят на открытие, затем идут волны продаж.
        dates = [self.start + i * DAY for i in range(364)
                 if demand(self.start + i * DAY)]
        weights = [demand(d) * (1 + 13 * .94 ** (d - self.start).days)
                   for d in dates]
        for i, (login, last, first, middle) in enumerate(identities):
            day = r.choices(dates, weights)[0]
            if i < 5:
                day = dates[14 + i * 3]
            elif i < 25:
                day = r.choice(dates[:240])
            year = day.year - int(r.triangular(18, 59, 26))
            registered = at(day, r.randint(7, 19), r.randrange(50))
            user = self.user("client", login, f"{last} {first} {middle}",
                             year, registered)
            self.log(registered, self.admin.id, user,
                     f"Регистрация клиента: {user.full_name}")
            if 5 <= i < 25:
                self.section(user, "female" if last.endswith("а") else "male",
                             retired=i in (8, 13))
            else:
                self.history(user)

    def sell(self, user, day, kind):
        product = self.rows[db.MembershipType][kind - 1]
        r = self.rng
        stamp = at(day, r.choice((7, 8, 10, 12, 15, 17, 18, 19)),
                   r.randint(0, 50))
        stamp = max(stamp, user.created_at + timedelta(minutes=4))
        days = product.duration_days
        card = self.add(
            db.ClientMembership, client_id=user.id, membership_type_id=kind,
            start_date=day, end_date=day + DAY * days if days else None,
            visits_left=product.visits_total, created_at=stamp,
            status="active",
        )
        self.log(stamp, self.admin.id, card,
                 f"Абонемент «{product.name}»: {user.full_name}")
        if product.price:
            self.add(db.Payment, client_id=user.id, amount=product.price,
                     method=r.choices(("card", "cash", "transfer"),
                                      (70, 16, 14))[0],
                     payment_date=stamp, client_membership_id=card.id,
                     accepted_by=self.admin.id)
        return card

    def visit(self, user, card, when):
        visit = self.add(db.Visit, client_membership_id=card.id,
                         visit_datetime=when, registered_by=self.admin.id)
        self.log(when, self.admin.id, visit, f"Вход: {user.full_name}")
        if card.visits_left is not None:
            card.visits_left -= 1
            if card.visits_left == 0:
                card.status = "used_up"

    def history(self, user):
        r = self.rng
        day = user.created_at.date()
        regular = user.login in ("ivanov", "petrova", "kuznetsova", "morozov")
        occasional = (user.login == "sokolov"
                      or (not regular and r.random() < .2))
        frequency = r.triangular(.21, .64, .39)
        group_rate = r.choice((.12, .34, .53, .72, .87))
        pt_rate = r.choice((0, .04, .10, .2, .31))
        coach = self.coaches[r.choice(tuple(SLOTS))].id
        favorites = r.sample(list(CLASSES), 3)
        morning = r.random() < .38
        last_visit = day - 5 * DAY
        while day < self.today:
            if not demand(day):
                day += DAY
                continue
            if occasional:
                kind = 5
            elif regular:
                kind = 4 if user.login == "ivanov" else 2
            else:
                kind = r.choices(range(1, 7), (39, 25, 10, 4, 7, 15))[0]
            card = self.sell(user, day, kind)
            while day < self.today:
                if card.end_date and day > card.end_date:
                    break
                chance = frequency * demand(day)
                if last_visit == day - DAY:
                    chance *= .64
                if demand(day) and (kind == 5 or r.random() < chance):
                    attended = self.activity(
                        user, card, day, coach, favorites, morning,
                        group_rate, pt_rate, walk_in=kind == 5,
                    )
                    if attended:
                        last_visit = day
                day += DAY
                if card.status == "used_up":
                    break
                if not regular and kind != 5 and r.random() < .0006:
                    card.status = "closed"
                    card.end_date = day - DAY
                    self.log(at(day - DAY, 22), self.admin.id, card,
                             f"Закрытие абонемента: {user.full_name}",
                             "update")
                    break
            if card.end_date and card.end_date < self.today:
                if card.status == "active":
                    card.status = "expired"
            if card.status == "active":
                self.reserve(user, card, coach, favorites, morning,
                             group_rate, pt_rate)
                break
            if user.login == "sokolov" or (not regular and r.random() < .09):
                break
            if not regular:
                day += DAY * (r.randint(8, 45) if occasional else
                              r.choice((0, 0, 1, 2, 3, 5, 8, 14, 21)))

    def reserve(self, user, card, coach, favorites, morning, group, personal):
        # По мере удаления от текущей даты доля предварительных записей падает.
        left = card.visits_left
        for i in range(PLAN_DAYS + 1):
            day = self.today + i * DAY
            if left == 0 or (card.end_date and day > card.end_date):
                break
            if self.rng.random() < .48 * (.82 ** i):
                if self.activity(user, card, day, coach, favorites, morning,
                                 group, personal) and left is not None:
                    left -= 1

    def activity(self, user, card, day, coach, favorites, morning,
                 group_rate, pt_rate, walk_in=False):
        r = self.rng
        future = day >= self.today
        earliest = card.created_at + timedelta(minutes=30)
        if not walk_in and r.random() < pt_rate:
            slots = [s for s in self.slots[day] if self.taken[s] < s.capacity
                     and s.start_time >= earliest and s.trainer_id == coach]
            if slots:
                event = r.choice(slots)
                if not self.book(user, card, event, personal=True):
                    return False
                return self.arrive(user, card, event.start_time)
        if not walk_in and r.random() < group_rate:
            groups, weights = [], []
            for g in self.groups[day]:
                if (g.start_time < earliest or g.status == "cancelled"
                        or self.taken[g] >= g.capacity):
                    continue
                name = self.rows[db.GroupType][g.group_type_id - 1].name
                pref = 3 if name in favorites else 1
                timing = 2 if (g.start_time.hour < 13) == morning else 1
                groups.append(g)
                weights.append(pref * timing * CLASSES[name][1])
            if groups:
                event = r.choices(groups, weights)[0]
                if not self.book(user, card, event, personal=False):
                    return False
                return self.arrive(user, card, event.start_time)
        if future:
            return False
        hours = (7, 8, 9, 10, 11, 12, 14, 16, 17, 18, 19, 20)
        hour = r.choices(hours, (6, 9, 6, 4, 3, 5, 3, 5, 9, 15, 14, 8))[0]
        if morning and r.random() < .65:
            hour = r.randint(7, 11)
        when = max(at(day, hour, r.randrange(60)),
                   card.created_at + timedelta(minutes=r.randint(1, 10)))
        self.visit(user, card, when)
        return True

    def arrive(self, user, card, start):
        if start.date() < self.today:
            early = timedelta(minutes=self.rng.randint(4, 21))
            self.visit(user, card, start - early)
        return True

    def book(self, user, card, event, personal):
        r = self.rng
        start = event.start_time
        future = start.date() >= self.today
        stamp = max(card.created_at + timedelta(minutes=2),
                    start - timedelta(minutes=r.randint(35, 6 * 1440)))
        if future:
            lag = timedelta(minutes=r.randint(120, 900), seconds=59)
            stamp = min(stamp, self.cutoff - lag)
            stamp = max(stamp, card.created_at + timedelta(minutes=2))
        if stamp.hour < 7:
            previous = at(stamp.date() - DAY, 21, r.randrange(60))
            stamp = max(card.created_at + timedelta(minutes=2), previous)
        limit = CANCEL_PERSONAL_HOURS if personal else CANCEL_GROUP_HOURS
        deadline = start - timedelta(hours=limit)
        status = "booked" if personal else "enrolled"
        if not future:
            status = "done" if personal else "attended"
            if r.random() < .065 and stamp < deadline - timedelta(hours=1):
                status = "cancelled"
            elif r.random() < (.035 if personal else .055):
                status = "no_show"
        trainer = self.rows[db.TrainerProfile][event.trainer_id - 1]
        if status != "cancelled":
            self.taken[event] += 1
        if personal:
            item = self.add(
                db.PersonalTraining, slot_id=event.id, client_id=user.id,
                trainer_id=trainer.id, status=status, created_at=stamp,
                price=trainer.personal_price, club_share=trainer.club_share,
            )
            if status in ACTIVE_TRAINING_STATUSES:
                self.occupied[event] += 1
            event.is_booked = self.occupied[event] == event.capacity
            name = "Персональная тренировка"
            if status == "done":
                self.add(db.Payment, client_id=user.id, amount=item.price,
                         method=PERSONAL_PAYMENT_METHOD,
                         payment_date=event.end_time,
                         personal_training_id=item.id,
                         accepted_by=trainer.user_id)
        else:
            item = self.add(
                db.GroupEnrollment, group_session_id=event.id,
                client_id=user.id, enrolled_at=stamp, status=status,
            )
            name = self.rows[db.GroupType][event.group_type_id - 1].name
        self.log(stamp, user.id, item,
                 f"{name}, запись на {start:%d.%m %H:%M}")
        if status == "cancelled":
            self.log(stamp + (deadline - stamp) / 2, user.id, item,
                     f"Отмена записи: {name}", "update")
        elif status in ("done", "no_show"):
            label = "Проведена" if status == "done" else "Неявка"
            self.log(event.end_time, trainer.user_id, item,
                     f"{label}: {user.full_name}", "update")
        return status not in ("no_show", "cancelled")


    def section(self, user, gender, retired):
        r = self.rng
        head = self.coaches["coach"].user_id
        joined = user.created_at.date()
        left = joined + 90 * DAY if retired else None
        card = self.sell(user, joined, 7)
        member = self.add(db.SectionMember, client_id=user.id,
                          joined_at=joined, left_at=left, added_by=head,
                          gender=gender)
        self.log(card.created_at, head, member,
                 f"Приём в секцию ТА: {user.full_name}")
        levels = MEN if gender == "male" else WOMEN
        weight = r.choice(list(levels)[1:-1])
        total = int(levels[weight][-1] * r.uniform(.78, 1.42))
        exam = joined + r.randint(18, 50) * DAY
        days = r.sample(range(7), r.randint(4, 6))
        usual = r.choice(list(PART_HOURS))
        day = joined + DAY
        while day < (left or self.today):
            if day.weekday() in days and demand(day) and r.random() < .85:
                part = usual if r.random() < .8 else r.choice(list(PART_HOURS))
                start = at(day, PART_HOURS[part])
                self.arrive(user, card, start)
                marked = start + timedelta(minutes=r.randint(1, 25))
                mark = self.add(db.SectionAttendance, member_id=member.id,
                                session_date=day, session_part=part,
                                marked_by=head, marked_at=marked)
                self.log(marked, head, mark, f"Секция ТА: {user.full_name}")
                if day >= exam:
                    total += r.randint(-2, 9)
                    snatch = round(total * r.uniform(.435, .46))
                    when = start + timedelta(minutes=r.randint(75, 115))
                    record = self.add(
                        db.SectionRecord, member_id=member.id,
                        record_date=day, weight_class=weight,
                        snatch=snatch, clean_and_jerk=total - snatch,
                        created_by=head, created_at=when,
                    )
                    self.log(when, head, record,
                             f"Аттестация: {user.full_name}, сумма {total} кг")
                    exam = day + r.randint(45, 76) * DAY
            day += DAY
        if left:
            card.status = "closed"
            card.end_date = left
            self.log(at(left, 12), head, member,
                     f"Выбытие из секции: {user.full_name}", "update")

    def build(self):
        self.taken = defaultdict(int)
        self.catalogs()
        self.schedule()
        self.clients()
        for group in self.rows[db.GroupSession]:
            if group.status == "done":
                if not self.taken[group]:
                    group.status = "cancelled"
                else:
                    actor = self.rows[db.TrainerProfile][group.trainer_id - 1]
                    index = group.group_type_id - 1
                    name = self.rows[db.GroupType][index].name
                    self.log(group.end_time, actor.user_id, group,
                             f"Проведено занятие «{name}»", "update")
        for model, field in ((db.AuditLog, "created_at"),
                             (db.Payment, "payment_date")):
            rows = self.rows[model]
            rows.sort(key=lambda row: getattr(row, field))
            for i, row in enumerate(rows, 1):
                row.id = i
        users = self.rows[db.User]
        for field in ("last_name", "login", "phone", "email"):
            if len({getattr(u, field) for u in users}) != len(users):
                raise ValueError(f"Повторяется поле {field}")
        self.check_schedule()

    def check_schedule(self):
        busy = defaultdict(list)
        for model in (db.GroupSession, db.TrainerSlot):
            for event in self.rows[model]:
                if self.taken[event] > event.capacity:
                    raise ValueError("Превышена вместимость")
                busy[event.trainer_id].append(event)
                if model is db.GroupSession:
                    busy["hall"].append(event)
        for events in busy.values():
            events.sort(key=lambda e: e.start_time)
            for a, b in zip(events, events[1:]):
                if a.end_time > b.start_time:
                    raise ValueError(f"Пересечение занятий {b.start_time}")

    def passwords(self):
        users = self.rows[db.User]
        with ThreadPoolExecutor(max_workers=4) as pool:
            hashes = pool.map(hash_password, (user.login for user in users))
            for user, password in zip(users, hashes, strict=True):
                user.password_hash = password


def load(demo):
    # Порядок определяется внешними ключами, все 18 таблиц перечислены
    # явно. Служебные и добавленные впоследствии таблицы не очищаются.
    models = (
        db.User, db.TrainerProfile, db.Hall, db.GroupType, db.MembershipType,
        db.RankStandard, db.ScheduleTemplateItem, db.ClientMembership,
        db.SectionMember, db.SectionAttendance, db.SectionRecord,
        db.GroupSession, db.GroupEnrollment, db.TrainerSlot,
        db.PersonalTraining, db.Visit, db.Payment, db.AuditLog,
    )
    tables = ", ".join(m.__tablename__ for m in models)
    with engine.begin() as conn:
        execute = conn.exec_driver_sql
        execute("SET LOCAL lock_timeout = '5s'")
        execute("LOCK TABLE " + tables + " IN ACCESS EXCLUSIVE MODE")
        for model in models:
            if execute(f"SELECT 1 FROM {model.__tablename__} LIMIT 1").first():
                raise SystemExit("Для загрузки данных нужна пустая база.")
        execute("TRUNCATE " + tables + " RESTART IDENTITY")
        # После RESTART IDENTITY PostgreSQL выдаёт те же номера, что и
        # в памяти. COPY в порядке создания сохраняет ссылки и счётчики.
        with conn.connection.driver_connection.cursor() as cursor:
            for model in models:
                name = model.__tablename__
                fields = [c.name for c in model.__table__.columns
                          if c.name != "id"]
                query = f"COPY {name} ({', '.join(fields)}) FROM STDIN"
                with cursor.copy(query) as stream:
                    for row in demo.rows[model]:
                        values = tuple(getattr(row, f) for f in fields)
                        stream.write_row(values)
                count = len(demo.rows[model])
                actual = execute(f"SELECT count(*), max(id) FROM {name}").one()
                if actual != (count, count):
                    raise ValueError(f"Ошибка загрузки {name}")
                print(f"{name:26} {count:6}")
        execute("""
            UPDATE section_records r
            SET rank_code = calculate_rank(m.gender, r.weight_class,
                                           r.snatch + r.clean_and_jerk)
            FROM section_members m WHERE m.id = r.member_id
        """)
        verify(execute)


def verify(execute):
    checks = {
        "Два активных абонемента": """
            SELECT client_id FROM client_memberships WHERE status = 'active'
            GROUP BY client_id HAVING count(*) > 1""",
        "Неверный остаток посещений": """
            SELECT m.id FROM client_memberships m
            JOIN membership_types t ON t.id = m.membership_type_id
            LEFT JOIN visits v ON v.client_membership_id = m.id
            GROUP BY m.id, t.visits_total
            HAVING m.visits_left IS DISTINCT FROM t.visits_total - count(v.id)
        """,
        "Посещение вне срока абонемента": """
            SELECT v.id FROM visits v JOIN client_memberships m
            ON m.id = v.client_membership_id
            WHERE v.visit_datetime < m.created_at
               OR v.visit_datetime::date > m.end_date""",
        "Расхождение в оплатах": """
            WITH due AS (
                SELECT m.id AS card, NULL::integer AS training,
                       m.client_id, t.price AS amount
                FROM client_memberships m JOIN membership_types t
                  ON t.id = m.membership_type_id WHERE t.price > 0
                UNION ALL
                SELECT NULL, id, client_id, price FROM personal_trainings
                WHERE status = 'done'
            ), paid AS (
                SELECT client_membership_id, personal_training_id,
                       client_id, amount FROM payments
            )
            (TABLE due EXCEPT ALL TABLE paid)
            UNION ALL (TABLE paid EXCEPT ALL TABLE due)""",
    }
    for message, query in checks.items():
        if execute(query).first():
            raise ValueError(message)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--date", type=date.fromisoformat,
                        default=date.today(),
                        help="Дата среза в формате ГГГГ-ММ-ДД")
    args = parser.parse_args()
    if engine.url.host not in ("localhost", "127.0.0.1", "::1"):
        raise SystemExit("Заполнение разрешено только в локальной базе.")
    if engine.url.database in ("postgres", "template0", "template1"):
        raise SystemExit("Служебная база PostgreSQL.")
    with engine.connect() as conn:
        if conn.exec_driver_sql(
            "SELECT 1 FROM users LIMIT 1"
        ).first():
            raise SystemExit("В базе уже есть пользователи.")
    demo = Demo(args.date)
    print(f"База {engine.url.database}, {demo.start:%d.%m.%Y} — "
          f"{demo.today:%d.%m.%Y}. Подготовка данных...", flush=True)
    demo.build()
    demo.passwords()
    load(demo)
    print("Готово. Данные проверены и сохранены.")


if __name__ == "__main__":
    main()
