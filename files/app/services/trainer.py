from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from sqlalchemy import func, select

from app.core.audit import log_action
from app.core.constants import (
    ACTIVE_ENROLLMENT_STATUSES, ACTIVE_TRAINING_STATUSES,
    PERSONAL_DURATION_MINUTES, PERSONAL_SLOT_CAPACITY,
)
from app.core.security import hash_password, verify_password
from app.db.models import (
    ClientMembership, GroupEnrollment, GroupSession, GroupType, Payment,
    PersonalTraining, SectionMember, TrainerProfile, TrainerSlot, User, Visit,
)
from app.db.session import SessionLocal
from app.services.schedule import (
    ENROLL_STATUS, check_enrollment_mark, finish_session,
)
from app.services.users import ServiceError

TRAINING_STATUS = {
    "booked": "Записан", "done": "Проведена",
    "no_show": "Не явился", "cancelled": "Отменена",
}
PERSONAL_PAYMENT_METHOD = "cash"


def _register_personal_payment(s, actor_id: int, p: PersonalTraining) -> None:
    """Проведённая персоналка порождает оплату — иначе выручка
    в отчётах разойдётся с выплатами тренерам."""
    if p.price <= 0:
        return
    paid = s.scalar(
        select(func.count(Payment.id))
        .where(Payment.personal_training_id == p.id)
    )
    if paid:
        return
    s.add(Payment(
        client_id=p.client_id, amount=p.price,
        method=PERSONAL_PAYMENT_METHOD, personal_training_id=p.id,
        accepted_by=actor_id,
    ))


# ---------- Расписание ----------

@dataclass
class TrainerEvent:
    id: int
    kind: str
    title: str
    start_time: datetime
    end_time: datetime
    place: str
    people: str
    status: str


def trainer_schedule(
    trainer_id: int, date_from: date, date_to: date
) -> list[TrainerEvent]:
    start = datetime.combine(date_from, time.min)
    end = datetime.combine(date_to, time.max)
    events: list[TrainerEvent] = []

    enrolled = (
        select(
            GroupEnrollment.group_session_id.label("sid"),
            func.count(GroupEnrollment.id).label("cnt"),
        )
        .where(GroupEnrollment.status.in_(ACTIVE_ENROLLMENT_STATUSES))
        .group_by(GroupEnrollment.group_session_id)
        .subquery()
    )

    group_stmt = (
        select(GroupSession, GroupType, func.coalesce(enrolled.c.cnt, 0))
        .join(GroupType, GroupSession.group_type_id == GroupType.id)
        .outerjoin(enrolled, enrolled.c.sid == GroupSession.id)
        .where(
            GroupSession.trainer_id == trainer_id,
            GroupSession.start_time.between(start, end),
        )
    )

    personal_stmt = (
        select(PersonalTraining, TrainerSlot, User)
        .join(TrainerSlot, PersonalTraining.slot_id == TrainerSlot.id)
        .join(User, PersonalTraining.client_id == User.id)
        .where(
            PersonalTraining.trainer_id == trainer_id,
            TrainerSlot.start_time.between(start, end),
        )
    )

    with SessionLocal() as s:
        for g, t, cnt in s.execute(group_stmt):
            events.append(TrainerEvent(
                id=g.id, kind="group", title=t.name,
                start_time=g.start_time, end_time=g.end_time,
                place="Групповой зал",
                people=f"{cnt} / {g.capacity}", status=g.status,
            ))

        personal_by_slot: dict[int, list] = {}
        for p, slot, client in s.execute(personal_stmt):
            personal_by_slot.setdefault(slot.id, []).append((p, slot, client))

        for slot_id, items in personal_by_slot.items():
            _, slot, _ = items[0]
            names = ", ".join(c.full_name for _, _, c in items)
            statuses = {p.status for p, _, _ in items}
            status = (
                "done" if statuses == {"done"}
                else "cancelled" if statuses == {"cancelled"}
                else "booked"
            )
            events.append(TrainerEvent(
                id=slot.id, kind="personal",
                title=f"Персональная тренировка ({len(items)})",
                start_time=slot.start_time, end_time=slot.end_time,
                place="Тренажёрный зал",
                people=names, status=status,
            ))

    # при одинаковом начале порядок задаём сами, а не оставляем базе
    events.sort(key=lambda e: (e.start_time, e.kind, e.id))
    return events


# ---------- Слоты ----------

@dataclass
class SlotRow:
    id: int
    start_time: datetime
    end_time: datetime
    capacity: int
    booked: int
    clients: str


def list_slots(
    trainer_id: int, date_from: date, date_to: date
) -> list[SlotRow]:
    start = datetime.combine(date_from, time.min)
    end = datetime.combine(date_to, time.max)
    stmt = (
        select(TrainerSlot)
        .where(
            TrainerSlot.trainer_id == trainer_id,
            TrainerSlot.start_time.between(start, end),
        )
        .order_by(TrainerSlot.start_time, TrainerSlot.id)
    )
    with SessionLocal() as s:
        slots = list(s.scalars(stmt))

        # имена клиентов забираем одним запросом на все слоты сразу
        names_by_slot: dict[int, list[str]] = defaultdict(list)
        if slots:
            for slot_id, client in s.execute(
                select(PersonalTraining.slot_id, User)
                .join(User, PersonalTraining.client_id == User.id)
                .where(
                    PersonalTraining.slot_id.in_([x.id for x in slots]),
                    PersonalTraining.status.in_(ACTIVE_TRAINING_STATUSES),
                )
            ):
                names_by_slot[slot_id].append(client.full_name)

        result = []
        for slot in slots:
            names = names_by_slot[slot.id]
            result.append(SlotRow(
                id=slot.id, start_time=slot.start_time,
                end_time=slot.end_time, capacity=slot.capacity,
                booked=len(names),
                clients=", ".join(names) if names else "—",
            ))
        return result


def create_slots(
    actor_id: int, trainer_id: int, day: date,
    time_from: time, time_to: time, duration: int | None = None,
) -> int:
    duration = duration or PERSONAL_DURATION_MINUTES

    start = datetime.combine(day, time_from)
    finish = datetime.combine(day, time_to)
    if finish <= start:
        raise ServiceError("Время окончания должно быть позже начала")
    if start < datetime.now():
        raise ServiceError("Нельзя открыть слоты в прошлом")

    day_start = datetime.combine(day, time.min)
    day_end = datetime.combine(day, time.max)
    created = 0

    with SessionLocal() as s:
        profile = s.get(TrainerProfile, trainer_id)
        if profile is None:
            raise ServiceError("Профиль тренера не найден")
        if profile.is_head:
            raise ServiceError(
                "Главный тренер не проводит персональные тренировки"
            )

        existing = list(s.scalars(
            select(TrainerSlot).where(
                TrainerSlot.trainer_id == trainer_id,
                TrainerSlot.start_time.between(day_start, day_end),
            )
        ))
        busy = list(s.scalars(
            select(GroupSession).where(
                GroupSession.trainer_id == trainer_id,
                GroupSession.status != "cancelled",
                GroupSession.start_time.between(day_start, day_end),
            )
        ))

        cursor = start
        while cursor + timedelta(minutes=duration) <= finish:
            slot_end = cursor + timedelta(minutes=duration)
            conflict = (
                any(cursor < e.end_time and slot_end > e.start_time
                    for e in existing)
                or any(cursor < g.end_time and slot_end > g.start_time
                       for g in busy)
            )
            if not conflict:
                s.add(TrainerSlot(
                    trainer_id=trainer_id, start_time=cursor,
                    end_time=slot_end, capacity=PERSONAL_SLOT_CAPACITY,
                    is_booked=False,
                ))
                created += 1
            cursor = slot_end

        if created:
            log_action(
                s, actor_id, "create", "trainer_slots", None,
                f"Открыто слотов на {day:%d.%m.%Y}: {created}",
            )
        s.commit()

    if created == 0:
        raise ServiceError("Свободных интервалов в этом промежутке нет")
    return created


def delete_slot(actor_id: int, slot_id: int) -> None:
    with SessionLocal() as s:
        slot = s.get(TrainerSlot, slot_id)
        if slot is None:
            raise ServiceError("Слот не найден")
        booked = s.scalar(
            select(func.count(PersonalTraining.id)).where(
                PersonalTraining.slot_id == slot_id,
                PersonalTraining.status.in_(ACTIVE_TRAINING_STATUSES),
            )
        )
        if booked:
            raise ServiceError(
                f"На слот записано клиентов: {booked}. "
                "Сначала отмените тренировки"
            )
        s.delete(slot)
        log_action(
            s, actor_id, "delete", "trainer_slots", slot_id, "Удалён слот"
        )
        s.commit()


# ---------- Отметки ----------

def _own_session(s, trainer_id: int, session_id: int) -> GroupSession:
    g = s.get(GroupSession, session_id)
    if g is None or g.trainer_id != trainer_id:
        raise ServiceError("Занятие не найдено")
    return g


def mark_enrollment(
    actor_id: int, trainer_id: int, session_id: int,
    enrollment_id: int, status: str,
) -> None:
    with SessionLocal() as s:
        g = _own_session(s, trainer_id, session_id)
        e = s.get(GroupEnrollment, enrollment_id)
        if e is None or e.group_session_id != g.id:
            raise ServiceError("Запись не найдена")
        check_enrollment_mark(g, status)
        e.status = status
        log_action(
            s, actor_id, "update", "group_enrollments", e.id,
            f"Отметка посещаемости: {ENROLL_STATUS[status]}",
        )
        s.commit()


def complete_session(
    actor_id: int, trainer_id: int, session_id: int
) -> None:
    with SessionLocal() as s:
        finish_session(s, actor_id, _own_session(s, trainer_id, session_id))
        s.commit()


def _set_personal_status(
    s, actor_id: int, p: PersonalTraining, slot: TrainerSlot, status: str
) -> None:
    """Единственное место, где меняется статус персоналки тренером.

    Менять можно только запись в статусе «Записан»: иначе проведённую
    можно было отменить с уже созданной оплатой, а отменённую — провести.
    """
    if status not in TRAINING_STATUS or status == "booked":
        raise ServiceError("Неверный статус тренировки")
    if p.status != "booked":
        raise ServiceError(
            f"Статус тренировки уже изменён: "
            f"{TRAINING_STATUS[p.status].lower()}"
        )
    # отменить можно заранее, а провести — только то, что уже началось:
    # иначе в отчёты попадёт оплата за неоказанную тренировку
    started = slot.start_time <= datetime.now()
    if status in ("done", "no_show") and not started:
        raise ServiceError("Тренировка ещё не началась")
    if status == "cancelled" and started:
        raise ServiceError("Тренировка уже началась — отменить её нельзя")

    p.status = status
    if status == "done":
        _register_personal_payment(s, actor_id, p)
    if status == "cancelled":
        slot.is_booked = False
    log_action(
        s, actor_id, "update", "personal_trainings", p.id,
        f"Персональная тренировка: {TRAINING_STATUS[status]}",
    )


def mark_personal(
    actor_id: int, trainer_id: int, training_id: int, status: str
) -> None:
    with SessionLocal() as s:
        p = s.get(PersonalTraining, training_id)
        if p is None or p.trainer_id != trainer_id:
            raise ServiceError("Тренировка не найдена")
        slot = s.get(TrainerSlot, p.slot_id)
        _set_personal_status(s, actor_id, p, slot, status)
        s.commit()


def complete_slot(actor_id: int, trainer_id: int, slot_id: int) -> int:
    """«Провести» персоналку из расписания тренера.

    В расписании персоналка показана слотом — в нём до двух клиентов,
    поэтому проводятся все, кто записан. Возвращает их число.
    """
    with SessionLocal() as s:
        slot = s.get(TrainerSlot, slot_id)
        if slot is None or slot.trainer_id != trainer_id:
            raise ServiceError("Тренировка не найдена")
        booked = list(s.scalars(
            select(PersonalTraining)
            .where(
                PersonalTraining.slot_id == slot_id,
                PersonalTraining.status == "booked",
            )
            .order_by(PersonalTraining.id)
        ))
        if not booked:
            raise ServiceError("В этом слоте нет записанных клиентов")
        for p in booked:
            _set_personal_status(s, actor_id, p, slot, "done")
        s.commit()
        return len(booked)


# ---------- Клиенты тренера ----------

@dataclass
class TrainerClientRow:
    id: int
    full_name: str
    phone: str | None
    group_count: int
    personal_count: int
    last_visit: datetime | None
    in_section: bool


def trainer_clients(trainer_id: int) -> list[TrainerClientRow]:
    with SessionLocal() as s:
        group_rows = s.execute(
            select(
                GroupEnrollment.client_id,
                func.count(GroupEnrollment.id),
            )
            .join(
                GroupSession,
                GroupEnrollment.group_session_id == GroupSession.id,
            )
            .where(
                GroupSession.trainer_id == trainer_id,
                GroupEnrollment.status.in_(ACTIVE_ENROLLMENT_STATUSES),
            )
            .group_by(GroupEnrollment.client_id)
        ).all()

        personal_rows = s.execute(
            select(
                PersonalTraining.client_id,
                func.count(PersonalTraining.id),
            )
            .where(
                PersonalTraining.trainer_id == trainer_id,
                PersonalTraining.status.in_(ACTIVE_TRAINING_STATUSES),
            )
            .group_by(PersonalTraining.client_id)
        ).all()

        counts: dict[int, list[int]] = {}
        for cid, cnt in group_rows:
            counts.setdefault(cid, [0, 0])[0] = cnt
        for cid, cnt in personal_rows:
            counts.setdefault(cid, [0, 0])[1] = cnt

        client_ids = list(counts)
        users = {
            x.id: x for x in s.scalars(
                select(User).where(User.id.in_(client_ids))
            )
        } if client_ids else {}

        last_visits = dict(s.execute(
            select(
                ClientMembership.client_id,
                func.max(Visit.visit_datetime),
            )
            .join(Visit, Visit.client_membership_id == ClientMembership.id)
            .where(ClientMembership.client_id.in_(client_ids))
            .group_by(ClientMembership.client_id)
        ).all()) if client_ids else {}

        in_section = set(s.scalars(
            select(SectionMember.client_id).where(
                SectionMember.client_id.in_(client_ids),
                SectionMember.left_at.is_(None),
            )
        )) if client_ids else set()

        result = []
        for cid, (g_cnt, p_cnt) in counts.items():
            user = users.get(cid)
            if user is None:
                continue
            last = last_visits.get(cid)
            section = cid in in_section
            result.append(TrainerClientRow(
                id=cid, full_name=user.full_name, phone=user.phone,
                group_count=g_cnt, personal_count=p_cnt,
                last_visit=last, in_section=section,
            ))

        result.sort(key=lambda r: r.full_name)
        return result


# ---------- Статистика и профиль ----------

def trainer_stats(trainer_id: int, date_from: date, date_to: date) -> dict:
    start = datetime.combine(date_from, time.min)
    end = datetime.combine(date_to, time.max)
    with SessionLocal() as s:
        groups_done = s.scalar(
            select(func.count(GroupSession.id)).where(
                GroupSession.trainer_id == trainer_id,
                GroupSession.status == "done",
                GroupSession.start_time.between(start, end),
            )
        )
        groups_planned = s.scalar(
            select(func.count(GroupSession.id)).where(
                GroupSession.trainer_id == trainer_id,
                GroupSession.status == "planned",
                GroupSession.start_time.between(start, end),
            )
        )
        attended = s.scalar(
            select(func.count(GroupEnrollment.id))
            .join(
                GroupSession,
                GroupEnrollment.group_session_id == GroupSession.id,
            )
            .where(
                GroupSession.trainer_id == trainer_id,
                GroupEnrollment.status == "attended",
                GroupSession.start_time.between(start, end),
            )
        )
        no_shows = s.scalar(
            select(func.count(GroupEnrollment.id))
            .join(
                GroupSession,
                GroupEnrollment.group_session_id == GroupSession.id,
            )
            .where(
                GroupSession.trainer_id == trainer_id,
                GroupEnrollment.status == "no_show",
                GroupSession.start_time.between(start, end),
            )
        )
        personal_done = s.scalar(
            select(func.count(PersonalTraining.id))
            .join(TrainerSlot, PersonalTraining.slot_id == TrainerSlot.id)
            .where(
                PersonalTraining.trainer_id == trainer_id,
                PersonalTraining.status == "done",
                TrainerSlot.start_time.between(start, end),
            )
        )

        rows = s.execute(
            select(PersonalTraining.price, PersonalTraining.club_share)
            .join(TrainerSlot, PersonalTraining.slot_id == TrainerSlot.id)
            .where(
                PersonalTraining.trainer_id == trainer_id,
                PersonalTraining.status == "done",
                TrainerSlot.start_time.between(start, end),
            )
        ).all()

        gross = sum((price for price, _ in rows), Decimal("0"))
        club_cut = sum(
            (price * Decimal(share) / 100 for price, share in rows),
            Decimal("0"),
        )
        trainer_cut = gross - club_cut

    return {
        "groups_done": groups_done,
        "groups_planned": groups_planned,
        "attended": attended,
        "no_shows": no_shows,
        "personal_done": personal_done,
        "personal_gross": gross,
        "personal_payout": trainer_cut,
    }


def trainer_profile(trainer_id: int) -> dict:
    with SessionLocal() as s:
        p = s.get(TrainerProfile, trainer_id)
        if p is None:
            raise ServiceError("Профиль не найден")
        u = s.get(User, p.user_id)
        return {
            "full_name": u.full_name,
            "login": u.login,
            "phone": u.phone,
            "email": u.email,
            "specialization": p.specialization,
            "experience_years": p.experience_years,
            "description": p.description,
            "is_head": p.is_head,
            "payment_type": p.payment_type,
            "personal_price": p.personal_price,
            "club_share": p.club_share,
            "salary": p.salary,
            "hired_at": p.hired_at,
        }


def update_contacts(user_id: int, phone: str, email: str) -> None:
    with SessionLocal() as s:
        u = s.get(User, user_id)
        if u is None:
            raise ServiceError("Пользователь не найден")
        u.phone = phone.strip() or None
        u.email = email.strip() or None
        log_action(
            s, user_id, "update", "users", u.id,
            f"{u.full_name} изменил свои контакты",
        )
        s.commit()


def change_password(user_id: int, old: str, new: str) -> None:
    if len(new) < 4:
        raise ServiceError("Новый пароль должен быть не короче 4 символов")
    with SessionLocal() as s:
        u = s.get(User, user_id)
        if u is None:
            raise ServiceError("Пользователь не найден")
        if not verify_password(old, u.password_hash):
            raise ServiceError("Текущий пароль указан неверно")
        u.password_hash = hash_password(new)
        log_action(
            s, user_id, "update", "users", u.id,
            f"{u.full_name} сменил себе пароль",
        )
        s.commit()