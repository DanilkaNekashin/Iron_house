from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, time
from decimal import Decimal

from sqlalchemy import func, select

from app.core.constants import ACTIVE_ENROLLMENT_STATUSES, METHOD_LABELS
from app.db.models import (
    ClientMembership, GroupEnrollment, GroupSession, GroupType, MembershipType,
    Payment, PersonalTraining, TrainerProfile, TrainerSlot, User, Visit,
)
from app.db.session import SessionLocal

WEEKDAYS = ["Понедельник", "Вторник", "Среда", "Четверг",
            "Пятница", "Суббота", "Воскресенье"]
MONTHS = ["январь", "февраль", "март", "апрель", "май", "июнь",
          "июль", "август", "сентябрь", "октябрь", "ноябрь", "декабрь"]


def _bounds(d_from: date, d_to: date):
    return datetime.combine(d_from, time.min), datetime.combine(d_to, time.max)


# ---------- Финансы ----------

@dataclass
class FinanceReport:
    total: Decimal
    memberships: Decimal
    personal: Decimal
    club_income: Decimal
    trainer_payout: Decimal
    by_method: list[tuple[str, Decimal, int]]
    by_membership_type: list[tuple[str, int, Decimal]]


def finance_report(d_from: date, d_to: date) -> FinanceReport:
    start, end = _bounds(d_from, d_to)

    with SessionLocal() as s:
        total = s.scalar(
            select(func.coalesce(func.sum(Payment.amount), 0))
            .where(Payment.payment_date.between(start, end))
        )
        memberships = s.scalar(
            select(func.coalesce(func.sum(Payment.amount), 0))
            .where(
                Payment.payment_date.between(start, end),
                Payment.client_membership_id.isnot(None),
            )
        )
        personal = s.scalar(
            select(func.coalesce(func.sum(Payment.amount), 0))
            .where(
                Payment.payment_date.between(start, end),
                Payment.personal_training_id.isnot(None),
            )
        )

        rows = s.execute(
            select(PersonalTraining.price, PersonalTraining.club_share)
            .join(TrainerSlot, PersonalTraining.slot_id == TrainerSlot.id)
            .where(
                PersonalTraining.status == "done",
                TrainerSlot.start_time.between(start, end),
            )
        ).all()
        club_cut = sum(
            (p * Decimal(sh) / 100 for p, sh in rows), Decimal("0")
        )
        gross = sum((p for p, _ in rows), Decimal("0"))

        by_method = [
            (METHOD_LABELS.get(m, m), amount, cnt)
            for m, amount, cnt in s.execute(
                select(
                    Payment.method,
                    func.sum(Payment.amount),
                    func.count(Payment.id),
                )
                .where(Payment.payment_date.between(start, end))
                .group_by(Payment.method)
                .order_by(func.sum(Payment.amount).desc())
            )
        ]

        by_type = list(s.execute(
            select(
                MembershipType.name,
                func.count(Payment.id),
                func.sum(Payment.amount),
            )
            .join(
                ClientMembership,
                ClientMembership.id == Payment.client_membership_id,
            )
            .join(
                MembershipType,
                MembershipType.id == ClientMembership.membership_type_id,
            )
            .where(Payment.payment_date.between(start, end))
            .group_by(MembershipType.name)
            .order_by(func.sum(Payment.amount).desc())
        ))

    return FinanceReport(
        total=total, memberships=memberships, personal=personal,
        club_income=memberships + club_cut,
        trainer_payout=gross - club_cut,
        by_method=by_method, by_membership_type=by_type,
    )


# ---------- Тренеры ----------

@dataclass
class TrainerStatRow:
    full_name: str
    groups_done: int
    personal_done: int
    unique_clients: int
    revenue: Decimal
    payout: Decimal


def trainers_report(d_from: date, d_to: date) -> list[TrainerStatRow]:
    start, end = _bounds(d_from, d_to)
    result = []

    with SessionLocal() as s:
        trainers = list(s.execute(
            select(TrainerProfile, User)
            .join(User, TrainerProfile.user_id == User.id)
        ))

        # всё считаем разом и раскладываем по тренерам: иначе на каждого
        # тренера уходило по пять отдельных запросов
        groups_done = dict(s.execute(
            select(GroupSession.trainer_id, func.count(GroupSession.id))
            .where(
                GroupSession.status == "done",
                GroupSession.start_time.between(start, end),
            )
            .group_by(GroupSession.trainer_id)
        ).all())

        group_clients: dict[int, set[int]] = defaultdict(set)
        for tid, client_id in s.execute(
            select(GroupSession.trainer_id, GroupEnrollment.client_id)
            .join(
                GroupEnrollment,
                GroupEnrollment.group_session_id == GroupSession.id,
            )
            .where(
                GroupEnrollment.status == "attended",
                GroupSession.start_time.between(start, end),
            )
        ):
            group_clients[tid].add(client_id)

        personal_done: dict[int, int] = defaultdict(int)
        personal_clients: dict[int, set[int]] = defaultdict(set)
        revenue: dict[int, Decimal] = defaultdict(lambda: Decimal("0"))
        club: dict[int, Decimal] = defaultdict(lambda: Decimal("0"))
        for tid, client_id, price, share in s.execute(
            select(
                PersonalTraining.trainer_id, PersonalTraining.client_id,
                PersonalTraining.price, PersonalTraining.club_share,
            )
            .join(TrainerSlot, PersonalTraining.slot_id == TrainerSlot.id)
            .where(
                PersonalTraining.status == "done",
                TrainerSlot.start_time.between(start, end),
            )
        ):
            personal_done[tid] += 1
            personal_clients[tid].add(client_id)
            revenue[tid] += price
            club[tid] += price * Decimal(share) / 100

        for p, u in trainers:
            groups = groups_done.get(p.id, 0)
            personal = personal_done.get(p.id, 0)
            if groups == 0 and personal == 0:
                continue

            earned = revenue[p.id]
            result.append(TrainerStatRow(
                full_name=u.full_name + (" ★" if p.is_head else ""),
                groups_done=groups, personal_done=personal,
                unique_clients=len(
                    group_clients[p.id] | personal_clients[p.id]
                ),
                revenue=earned, payout=earned - club[p.id],
            ))

    result.sort(key=lambda r: -(r.groups_done + r.personal_done))
    return result


# ---------- Занятия ----------

@dataclass
class GroupTypeStatRow:
    name: str
    sessions: int
    enrollments: int
    attended: int
    avg_fill: int


def group_types_report(d_from: date, d_to: date) -> list[GroupTypeStatRow]:
    start, end = _bounds(d_from, d_to)
    result = []

    with SessionLocal() as s:
        sessions = dict(s.execute(
            select(
                GroupSession.group_type_id,
                func.count(GroupSession.id),
            )
            .where(
                GroupSession.status != "cancelled",
                GroupSession.start_time.between(start, end),
            )
            .group_by(GroupSession.group_type_id)
        ).all())
        capacity = dict(s.execute(
            select(
                GroupSession.group_type_id,
                func.sum(GroupSession.capacity),
            )
            .where(
                GroupSession.status != "cancelled",
                GroupSession.start_time.between(start, end),
            )
            .group_by(GroupSession.group_type_id)
        ).all())

        enrolled: dict[int, int] = defaultdict(int)
        attended: dict[int, int] = defaultdict(int)
        for type_id, status, cnt in s.execute(
            select(
                GroupSession.group_type_id,
                GroupEnrollment.status,
                func.count(GroupEnrollment.id),
            )
            .join(
                GroupEnrollment,
                GroupEnrollment.group_session_id == GroupSession.id,
            )
            .where(
                GroupSession.status != "cancelled",
                GroupSession.start_time.between(start, end),
            )
            .group_by(GroupSession.group_type_id, GroupEnrollment.status)
        ):
            if status in ACTIVE_ENROLLMENT_STATUSES:
                enrolled[type_id] += cnt
            if status == "attended":
                attended[type_id] += cnt

        for gtype in s.scalars(select(GroupType).order_by(GroupType.name)):
            held = sessions.get(gtype.id, 0)
            if not held:
                continue

            places = capacity.get(gtype.id) or 0
            fill = round(enrolled[gtype.id] / places * 100) if places else 0

            result.append(GroupTypeStatRow(
                name=gtype.name, sessions=held,
                enrollments=enrolled[gtype.id],
                attended=attended[gtype.id], avg_fill=fill,
            ))

    result.sort(key=lambda r: -r.enrollments)
    return result


# ---------- Посещаемость ----------

def visits_by_weekday(d_from: date, d_to: date) -> list[tuple[str, int]]:
    start, end = _bounds(d_from, d_to)
    with SessionLocal() as s:
        rows = dict(s.execute(
            select(
                func.extract("dow", Visit.visit_datetime),
                func.count(Visit.id),
            )
            .where(Visit.visit_datetime.between(start, end))
            .group_by(func.extract("dow", Visit.visit_datetime))
        ).all())
    # в PostgreSQL 0 — воскресенье
    order = [1, 2, 3, 4, 5, 6, 0]
    return [
        (WEEKDAYS[i], int(rows.get(dow, 0)))
        for i, dow in enumerate(order)
    ]


def visits_by_hour(d_from: date, d_to: date) -> list[tuple[str, int]]:
    start, end = _bounds(d_from, d_to)
    with SessionLocal() as s:
        rows = dict(s.execute(
            select(
                func.extract("hour", Visit.visit_datetime),
                func.count(Visit.id),
            )
            .where(Visit.visit_datetime.between(start, end))
            .group_by(func.extract("hour", Visit.visit_datetime))
        ).all())
    # рабочие часы показываем всегда, остальные — только если были приходы,
    # иначе посещение в 6:50 просто исчезло бы из отчёта
    hours = set(range(7, 23)) | {int(h) for h, cnt in rows.items() if cnt}
    return [(f"{h:02d}:00", int(rows.get(h, 0))) for h in sorted(hours)]


def visits_by_month(
    months: int = 12, *, client_id: int | None = None
) -> list[tuple[str, int, int]]:
    """Возвращает: месяц, посещений, уникальных клиентов."""
    today = date.today()

    periods = []
    for back in range(months - 1, -1, -1):
        year, month = today.year, today.month - back
        while month <= 0:
            month += 12
            year -= 1
        periods.append((year, month))

    first_year, first_month = periods[0]
    start, _ = _bounds(date(first_year, first_month, 1), today)
    _, end = _bounds(today, today)

    bucket = func.date_trunc("month", Visit.visit_datetime)
    filters = [Visit.visit_datetime.between(start, end)]
    if client_id is not None:
        filters.append(ClientMembership.client_id == client_id)
    with SessionLocal() as s:
        rows = {
            (d.year, d.month): (count, clients)
            for d, count, clients in s.execute(
                select(
                    bucket,
                    func.count(Visit.id),
                    func.count(func.distinct(ClientMembership.client_id)),
                )
                .join(
                    ClientMembership,
                    Visit.client_membership_id == ClientMembership.id,
                )
                .where(*filters)
                .group_by(bucket)
            )
        }

    return [
        (f"{MONTHS[month - 1]} {year}", *rows.get((year, month), (0, 0)))
        for year, month in periods
    ]


# ---------- Клиенты ----------

@dataclass
class ClientsReport:
    active: int
    expired: int
    used_up: int
    closed: int
    without_membership: int
    top_visitors: list[tuple[str, int, str]]


def clients_report(d_from: date, d_to: date) -> ClientsReport:
    start, end = _bounds(d_from, d_to)

    with SessionLocal() as s:
        counts = dict(s.execute(
            select(ClientMembership.status, func.count(ClientMembership.id))
            .group_by(ClientMembership.status)
        ).all())

        total_clients = s.scalar(
            select(func.count(User.id)).where(
                User.role == "client", User.is_active.is_(True)
            )
        ) or 0
        with_active = s.scalar(
            select(func.count(func.distinct(ClientMembership.client_id)))
            .where(ClientMembership.status == "active")
        ) or 0

        top = list(s.execute(
            select(
                User.last_name, User.first_name,
                func.count(Visit.id).label("cnt"),
                func.max(Visit.visit_datetime),
            )
            .select_from(Visit)
            .join(
                ClientMembership,
                Visit.client_membership_id == ClientMembership.id,
            )
            .join(User, ClientMembership.client_id == User.id)
            .where(Visit.visit_datetime.between(start, end))
            .group_by(User.id, User.last_name, User.first_name)
            .order_by(func.count(Visit.id).desc())
            .limit(15)
        ))

    return ClientsReport(
        active=counts.get("active", 0),
        expired=counts.get("expired", 0),
        used_up=counts.get("used_up", 0),
        closed=counts.get("closed", 0),
        without_membership=total_clients - with_active,
        top_visitors=[
            (f"{ln} {fn}", cnt, last.strftime("%d.%m.%Y"))
            for ln, fn, cnt, last in top
        ],
    )