"""Данные для печати берутся из той же выборки, что и вкладки."""
from dataclasses import dataclass


@dataclass
class Table:
    title: str
    labels: tuple
    widths: tuple
    rows: list
    total: tuple = ()


@dataclass
class Report:
    title: str
    note: str
    metrics: tuple
    tables: list


def rub(value):
    return f"{value:,.2f}".replace(",", " ").replace(".", ",")


def percent(value, base):
    return f"{value * 100 / base:.1f}%".replace(".", ",") if base else "—"


def finance(fin):
    count = sum(n for _, _, n in fin.by_method)
    types = [(name, n, rub(v)) for name, n, v in fin.by_membership_type]
    methods = [
        (name, n, rub(v), percent(v, fin.total))
        for name, v, n in fin.by_method
    ]
    return Report(
        "Финансовый отчёт",
        "Выручка учитывается по дате оплаты. Выплаты тренерам "
        "рассчитаны по дате проведённой тренировки.",
        (("Выручка, руб.", rub(fin.total)),
         ("Доход клуба, руб.", rub(fin.club_income)),
         ("К выплате тренерам, руб.", rub(fin.trainer_payout))),
        [
            Table("Выручка по видам услуг",
                  ("Услуга", "Сумма, руб.", "Доля"), (260, 160, 100),
                  [(name, rub(v), percent(v, fin.total)) for name, v in (
                      ("Абонементы", fin.memberships),
                      ("Персональные тренировки", fin.personal))]),
            Table("Способы оплаты",
                  ("Способ", "Операций", "Сумма, руб.", "Доля"),
                  (185, 90, 155, 90), methods,
                  ("Итого", count, rub(fin.total), percent(fin.total, fin.total))),
            Table("Продажи абонементов",
                  ("Тариф", "Продано", "Сумма, руб."), (265, 95, 160),
                  types, ("Итого", sum(r[1] for r in types),
                          rub(fin.memberships))),
        ],
    )


def trainers(rows):
    groups = sum(r.groups_done for r in rows)
    one = sum(r.personal_done for r in rows)
    revenue = sum(r.revenue for r in rows)
    payout = sum(r.payout for r in rows)
    return Report(
        "Загрузка тренеров",
        "У каждого тренера клиент учтён один раз. "
        "Суммы указаны за персональные тренировки.",
        (("Тренеров с занятиями", len(rows)), ("Групповых занятий", groups),
         ("Персональных тренировок", one)),
        [Table("Проведённые занятия и расчёты с тренерами",
               ("Тренер", "Групп.", "Перс.", "Всего", "Клиентов",
                "Выручка, руб.", "К выплате, руб."),
               (137, 45, 40, 43, 60, 97, 98),
               [(r.full_name.replace(" ★", " (гл. тренер)"),
                 r.groups_done, r.personal_done,
                 r.groups_done + r.personal_done, r.unique_clients,
                 rub(r.revenue), rub(r.payout)) for r in rows],
               ("Итого", groups, one, groups + one, "—",
                rub(revenue), rub(payout)))],
    )


def groups(rows):
    sessions = sum(r.sessions for r in rows)
    booked = sum(r.enrollments for r in rows)
    visits = sum(r.attended for r in rows)
    return Report(
        "Востребованность групповых занятий",
        "Заполняемость показывает долю занятых мест. "
        "Отменённые занятия в расчёт не входят.",
        (("Занятий", sessions), ("Записей", booked), ("Посещений", visits)),
        [Table("Показатели по направлениям",
               ("Направление", "Занятий", "Записей", "Явок", "Заполняемость"),
               (215, 70, 70, 55, 110),
               [(r.name, r.sessions, r.enrollments, r.attended,
                 f"{r.avg_fill}%") for r in rows],
               ("Итого", sessions, booked, visits, "—"))],
    )


def visits(weekdays, hours, months):
    count = sum(n for _, n in weekdays)

    def peak(rows):
        return max(rows, key=lambda r: r[1])[0] if count else "—"

    def distribution(title, label, rows):
        return Table(
            title, (label, "Посещений", "Доля"), (240, 145, 135),
            [(name, n, percent(n, count)) for name, n in rows],
            ("Итого", count, percent(count, count)),
        )

    return Report(
        "Посещаемость зала",
        "Каждый зарегистрированный вход считается одним посещением. "
        "Отметки о явке на занятия отдельно не прибавляются.",
        (("Посещений", count), ("Самый загруженный день", peak(weekdays)),
         ("Пиковый час", peak(hours))),
        [distribution("Посещения по дням недели", "День", weekdays),
         Table("Справочно за последние 12 месяцев на дату формирования",
               ("Месяц", "Посещений", "Уникальных клиентов"),
               (210, 135, 175), months),
         distribution("Посещения по часам", "Начало часа", hours)],
    )


def clients(c):
    return Report(
        "Клиенты и абонементы",
        "Статусы абонементов указаны на сегодня. "
        "Посещения подсчитаны за выбранный период.",
        (("Активных абонементов", c.active),
         ("Клиентов без абонемента", c.without_membership),
         ("Истёкших абонементов", c.expired)),
        [Table("Абонементы по статусам", ("Статус", "Количество"),
               (330, 190), [("Активные", c.active), ("Истёкшие", c.expired),
                            ("Израсходованные", c.used_up),
                            ("Закрытые досрочно", c.closed)]),
         Table("Самые частые посетители за период",
               ("Клиент", "Посещений", "Последний визит"),
               (260, 110, 150), c.top_visitors)],
    )

