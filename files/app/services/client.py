from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from sqlalchemy import func, select

from app.core.audit import log_action
from app.core.constants import (
    ACTIVE_ENROLLMENT_STATUSES, ACTIVE_TRAINING_STATUSES,
    CANCEL_GROUP_HOURS, CANCEL_PERSONAL_HOURS,
    MEMBERSHIP_STATUS_LABELS, METHOD_LABELS,
)
from app.db.models import (
    ClientMembership, GroupEnrollment, GroupSession, GroupType, Hall,
    MembershipType, Payment, PersonalTraining, SectionMember,
    TrainerProfile, TrainerSlot, User, Visit,
)
from app.db.session import SessionLocal
from app.services.memberships import refresh_statuses
from app.services.users import ServiceError


# ---------- Абонемент ----------

@dataclass
class MembershipInfo:
    has_active: bool
    type_name: str | None
    kind: str | None
    start_date: date | None
    end_date: date | None
    visits_left: int | None
    days_left: int | None
    status: str
    in_section: bool
    section_since: date | None


def my_membership(client_id: int) -> MembershipInfo:
    refresh_statuses()

    with SessionLocal() as s:
        section = s.scalar(
            select(SectionMember).where(
                SectionMember.client_id == client_id,
                SectionMember.left_at.is_(None),
            )
        )
        m = s.scalar(
            select(ClientMembership)
            .where(
                ClientMembership.client_id == client_id,
                ClientMembership.status == "active",
            )
            .order_by(ClientMembership.created_at.desc())
        )
        if m is None:
            return MembershipInfo(
                has_active=False, type_name=None, kind=None,
                start_date=None, end_date=None, visits_left=None,
                days_left=None, status="Нет действующего абонемента",
                in_section=section is not None,
                section_since=section.joined_at if section else None,
            )

        mtype = s.get(MembershipType, m.membership_type_id)
        days_left = None
        if m.end_date:
            days_left = (m.end_date - date.today()).days

        return MembershipInfo(
            has_active=True, type_name=mtype.name, kind=mtype.kind,
            start_date=m.start_date, end_date=m.end_date,
            visits_left=m.visits_left, days_left=days_left,
            status="Активен",
            in_section=section is not None,
            section_since=section.joined_at if section else None,
        )


@dataclass
class HistoryRow:
    id: int
    label: str
    date_value: datetime
    extra: str


def my_visits(client_id: int, limit: int = 200) -> list[HistoryRow]:
    stmt = (
        select(Visit, MembershipType)
        .join(
            ClientMembership,
            Visit.client_membership_id == ClientMembership.id,
        )
        .join(
            MembershipType,
            ClientMembership.membership_type_id == MembershipType.id,
        )
        .where(ClientMembership.client_id == client_id)
        .order_by(Visit.visit_datetime.desc(), Visit.id.desc())
        .limit(limit)
    )
    with SessionLocal() as s:
        return [
            HistoryRow(
                id=v.id, label=t.name,
                date_value=v.visit_datetime, extra="",
            )
            for v, t in s.execute(stmt)
        ]


def my_payments(client_id: int) -> list[tuple[datetime, Decimal, str, str]]:
    stmt = (
        select(Payment, MembershipType.name)
        .outerjoin(
            ClientMembership,
            Payment.client_membership_id == ClientMembership.id,
        )
        .outerjoin(
            MembershipType,
            ClientMembership.membership_type_id == MembershipType.id,
        )
        .where(Payment.client_id == client_id)
        .order_by(Payment.payment_date.desc(), Payment.id.desc())
    )
    with SessionLocal() as s:
        result = []
        for p, type_name in s.execute(stmt):
            if p.client_membership_id:
                target = type_name or "Абонемент"
            elif p.personal_training_id:
                target = "Персональная тренировка"
            else:
                target = "—"
            result.append((
                p.payment_date, p.amount,
                METHOD_LABELS.get(p.method, p.method), target,
            ))
        return result


def my_memberships_history(client_id: int) -> list[tuple]:
    stmt = (
        select(ClientMembership, MembershipType)
        .join(
            MembershipType,
            ClientMembership.membership_type_id == MembershipType.id,
        )
        .where(ClientMembership.client_id == client_id)
        .order_by(
            ClientMembership.created_at.desc(), ClientMembership.id.desc()
        )
    )
    with SessionLocal() as s:
        return [
            (
                t.name,
                m.start_date.strftime("%d.%m.%Y"),
                m.end_date.strftime("%d.%m.%Y") if m.end_date else "—",
                m.visits_left if m.visits_left is not None else "—",
                MEMBERSHIP_STATUS_LABELS.get(m.status, m.status),
            )
            for m, t in s.execute(stmt)
        ]


# ---------- Групповые занятия ----------

@dataclass
class ScheduleRow:
    id: int
    type_name: str
    trainer_name: str
    hall_name: str
    start_time: datetime
    end_time: datetime
    capacity: int
    enrolled: int
    kind: str
    my_status: str | None
    enrollment_id: int | None


def available_sessions(
    client_id: int, date_from: date, date_to: date
) -> list[ScheduleRow]:
    # начавшиеся занятия не предлагаем: записаться на них enroll не даст
    start = max(datetime.combine(date_from, time.min), datetime.now())
    end = datetime.combine(date_to, time.max)

    counts = (
        select(
            GroupEnrollment.group_session_id.label("sid"),
            func.count(GroupEnrollment.id).label("cnt"),
        )
        .where(GroupEnrollment.status.in_(ACTIVE_ENROLLMENT_STATUSES))
        .group_by(GroupEnrollment.group_session_id)
        .subquery()
    )

    stmt = (
        select(
            GroupSession, GroupType, Hall, User,
            func.coalesce(counts.c.cnt, 0),
        )
        .join(GroupType, GroupSession.group_type_id == GroupType.id)
        .join(Hall, GroupSession.hall_id == Hall.id)
        .join(TrainerProfile, GroupSession.trainer_id == TrainerProfile.id)
        .join(User, TrainerProfile.user_id == User.id)
        .outerjoin(counts, counts.c.sid == GroupSession.id)
        .where(
            GroupSession.start_time.between(start, end),
            GroupSession.status == "planned",
        )
        .order_by(GroupSession.start_time, GroupSession.id)
    )

    with SessionLocal() as s:
        # записи клиента забираем разом, иначе запрос на каждое занятие
        mine_by_session = {
            e.group_session_id: e
            for e in s.scalars(
                select(GroupEnrollment)
                .join(
                    GroupSession,
                    GroupEnrollment.group_session_id == GroupSession.id,
                )
                .where(
                    GroupEnrollment.client_id == client_id,
                    GroupEnrollment.status.in_(ACTIVE_ENROLLMENT_STATUSES),
                    GroupSession.start_time.between(start, end),
                )
            )
        }

        result = []
        for g, t, h, u, cnt in s.execute(stmt):
            mine = mine_by_session.get(g.id)
            result.append(ScheduleRow(
                id=g.id, type_name=t.name, trainer_name=u.full_name,
                hall_name=h.name, start_time=g.start_time,
                end_time=g.end_time, capacity=g.capacity, enrolled=cnt,
                kind=g.kind,
                my_status=mine.status if mine else None,
                enrollment_id=mine.id if mine else None,
            ))
        return result


def enroll(client_id: int, session_id: int) -> None:
    refresh_statuses()

    with SessionLocal() as s:
        g = s.get(GroupSession, session_id)
        if g is None or g.status != "planned":
            raise ServiceError("Занятие недоступно для записи")
        if g.start_time < datetime.now():
            raise ServiceError("Занятие уже началось")

        gtype = s.get(GroupType, g.group_type_id)

        active = s.scalar(
            select(ClientMembership).where(
                ClientMembership.client_id == client_id,
                ClientMembership.status == "active",
            )
        )
        if active is None:
            raise ServiceError(
                "Для записи нужен действующий абонемент"
            )
        # абонемент должен действовать в день занятия, а не только сегодня
        day = g.start_time.date()
        if active.start_date > day:
            raise ServiceError(
                f"Абонемент начнёт действовать "
                f"{active.start_date:%d.%m.%Y} — на занятие {day:%d.%m.%Y} "
                f"по нему записаться нельзя"
            )
        if active.end_date is not None and active.end_date < day:
            raise ServiceError(
                f"Абонемент действует до {active.end_date:%d.%m.%Y} — "
                f"на занятие {day:%d.%m.%Y} по нему записаться нельзя"
            )

        taken = s.scalar(
            select(func.count(GroupEnrollment.id)).where(
                GroupEnrollment.group_session_id == session_id,
                GroupEnrollment.status.in_(ACTIVE_ENROLLMENT_STATUSES),
            )
        )
        if taken >= g.capacity:
            raise ServiceError("Свободных мест нет")

        existing = s.scalar(
            select(GroupEnrollment).where(
                GroupEnrollment.group_session_id == session_id,
                GroupEnrollment.client_id == client_id,
            )
        )
        if existing:
            if existing.status in ("enrolled", "attended"):
                raise ServiceError("Вы уже записаны на это занятие")
            existing.status = "enrolled"
            existing.enrolled_at = datetime.now()
            enrollment = existing
        else:
            enrollment = GroupEnrollment(
                group_session_id=session_id, client_id=client_id,
                status="enrolled",
            )
            s.add(enrollment)
            s.flush()

        log_action(
            s, client_id, "create", "group_enrollments", enrollment.id,
            f"Запись на занятие «{gtype.name}» {g.start_time:%d.%m %H:%M}",
        )
        s.commit()


def cancel_enrollment(client_id: int, enrollment_id: int) -> None:
    with SessionLocal() as s:
        e = s.get(GroupEnrollment, enrollment_id)
        if e is None or e.client_id != client_id:
            raise ServiceError("Запись не найдена")
        g = s.get(GroupSession, e.group_session_id)
        if g.start_time - datetime.now() < timedelta(hours=CANCEL_GROUP_HOURS):
            raise ServiceError(
                f"Отменить запись можно не позднее чем "
                f"за {CANCEL_GROUP_HOURS} ч. до начала"
            )
        e.status = "cancelled"
        log_action(
            s, client_id, "update", "group_enrollments", e.id,
            "Отмена записи на занятие",
        )
        s.commit()


@dataclass
class MyEnrollmentRow:
    id: int
    type_name: str
    trainer_name: str
    start_time: datetime
    end_time: datetime
    status: str
    session_status: str


def my_enrollments(client_id: int, upcoming: bool = True) -> list[MyEnrollmentRow]:
    stmt = (
        select(GroupEnrollment, GroupSession, GroupType, User)
        .join(GroupSession, GroupEnrollment.group_session_id == GroupSession.id)
        .join(GroupType, GroupSession.group_type_id == GroupType.id)
        .join(TrainerProfile, GroupSession.trainer_id == TrainerProfile.id)
        .join(User, TrainerProfile.user_id == User.id)
        .where(GroupEnrollment.client_id == client_id)
    )
    if upcoming:
        stmt = stmt.where(
            GroupSession.start_time >= datetime.now(),
            GroupEnrollment.status == "enrolled",
        ).order_by(GroupSession.start_time, GroupSession.id)
    else:
        stmt = stmt.where(
            GroupSession.start_time < datetime.now()
        ).order_by(GroupSession.start_time.desc(), GroupSession.id.desc())

    with SessionLocal() as s:
        return [
            MyEnrollmentRow(
                id=e.id, type_name=t.name, trainer_name=u.full_name,
                start_time=g.start_time, end_time=g.end_time,
                status=e.status, session_status=g.status,
            )
            for e, g, t, u in s.execute(stmt)
        ]


# ---------- Персональные тренировки ----------

@dataclass
class FreeSlotRow:
    id: int
    trainer_id: int
    trainer_name: str
    specialization: str | None
    start_time: datetime
    end_time: datetime
    price: Decimal
    free_places: int
    capacity: int


def free_slots(date_from: date, date_to: date) -> list[FreeSlotRow]:
    start = max(datetime.combine(date_from, time.min), datetime.now())
    end = datetime.combine(date_to, time.max)

    taken = (
        select(
            PersonalTraining.slot_id.label("sid"),
            func.count(PersonalTraining.id).label("cnt"),
        )
        .where(PersonalTraining.status.in_(ACTIVE_TRAINING_STATUSES))
        .group_by(PersonalTraining.slot_id)
        .subquery()
    )

    stmt = (
        select(
            TrainerSlot, TrainerProfile, User,
            func.coalesce(taken.c.cnt, 0),
        )
        .join(TrainerProfile, TrainerSlot.trainer_id == TrainerProfile.id)
        .join(User, TrainerProfile.user_id == User.id)
        .outerjoin(taken, taken.c.sid == TrainerSlot.id)
        .where(
            TrainerSlot.start_time.between(start, end),
            TrainerProfile.personal_price.isnot(None),
            TrainerProfile.is_head.is_(False),
            User.is_active.is_(True),
        )
        .order_by(TrainerSlot.start_time, TrainerSlot.id)
    )
    with SessionLocal() as s:
        result = []
        for slot, p, u, busy in s.execute(stmt):
            free = slot.capacity - busy
            if free <= 0:
                continue
            result.append(FreeSlotRow(
                id=slot.id, trainer_id=p.id, trainer_name=u.full_name,
                specialization=p.specialization,
                start_time=slot.start_time, end_time=slot.end_time,
                price=p.personal_price, free_places=free,
                capacity=slot.capacity,
            ))
        return result


def book_slot(client_id: int, slot_id: int) -> None:
    with SessionLocal() as s:
        slot = s.get(TrainerSlot, slot_id)
        if slot is None:
            raise ServiceError("Слот не найден")
        if slot.start_time < datetime.now():
            raise ServiceError("Время уже прошло")

        profile = s.get(TrainerProfile, slot.trainer_id)
        if profile is None or profile.personal_price is None:
            raise ServiceError("Тренер не проводит персональные тренировки")

        mine = s.scalar(
            select(PersonalTraining).where(
                PersonalTraining.slot_id == slot_id,
                PersonalTraining.client_id == client_id,
                PersonalTraining.status.in_(ACTIVE_TRAINING_STATUSES),
            )
        )
        if mine:
            raise ServiceError("Вы уже записаны на это время")

        taken = s.scalar(
            select(func.count(PersonalTraining.id)).where(
                PersonalTraining.slot_id == slot_id,
                PersonalTraining.status.in_(ACTIVE_TRAINING_STATUSES),
            )
        )
        if taken >= slot.capacity:
            raise ServiceError("Свободных мест на это время нет")

        training = PersonalTraining(
            slot_id=slot.id, client_id=client_id,
            trainer_id=profile.id, price=profile.personal_price,
            club_share=profile.club_share,
            status="booked",
        )
        s.add(training)
        s.flush()
        if taken + 1 >= slot.capacity:
            slot.is_booked = True

        log_action(
            s, client_id, "create", "personal_trainings", training.id,
            f"Запись на персональную тренировку {slot.start_time:%d.%m %H:%M}",
        )
        s.commit()


@dataclass
class MyTrainingRow:
    id: int
    trainer_name: str
    start_time: datetime
    end_time: datetime
    price: Decimal
    status: str


def my_trainings(client_id: int) -> list[MyTrainingRow]:
    stmt = (
        select(PersonalTraining, TrainerSlot, User)
        .join(TrainerSlot, PersonalTraining.slot_id == TrainerSlot.id)
        .join(
            TrainerProfile, PersonalTraining.trainer_id == TrainerProfile.id
        )
        .join(User, TrainerProfile.user_id == User.id)
        .where(PersonalTraining.client_id == client_id)
        .order_by(TrainerSlot.start_time.desc(), PersonalTraining.id.desc())
    )
    with SessionLocal() as s:
        return [
            MyTrainingRow(
                id=p.id, trainer_name=u.full_name,
                start_time=slot.start_time, end_time=slot.end_time,
                price=p.price, status=p.status,
            )
            for p, slot, u in s.execute(stmt)
        ]


def cancel_training(client_id: int, training_id: int) -> None:
    with SessionLocal() as s:
        p = s.get(PersonalTraining, training_id)
        if p is None or p.client_id != client_id:
            raise ServiceError("Тренировка не найдена")
        if p.status != "booked":
            raise ServiceError("Тренировку уже нельзя отменить")
        slot = s.get(TrainerSlot, p.slot_id)
        if slot.start_time - datetime.now() < timedelta(
            hours=CANCEL_PERSONAL_HOURS
        ):
            raise ServiceError(
                f"Отменить можно не позднее чем "
                f"за {CANCEL_PERSONAL_HOURS} ч. до начала"
            )
        p.status = "cancelled"
        slot.is_booked = False
        log_action(
            s, client_id, "update", "personal_trainings", p.id,
            "Отмена персональной тренировки",
        )
        s.commit()


def my_profile(client_id: int) -> dict:
    with SessionLocal() as s:
        u = s.get(User, client_id)
        if u is None:
            raise ServiceError("Пользователь не найден")
        return {
            "full_name": u.full_name, "login": u.login,
            "phone": u.phone, "email": u.email,
            "birth_date": u.birth_date, "created_at": u.created_at,
        }