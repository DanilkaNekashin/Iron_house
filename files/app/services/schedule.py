from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from sqlalchemy import and_, func, select

from app.core.audit import log_action
from app.core.constants import (
    ACTIVE_ENROLLMENT_STATUSES, ACTIVE_TRAINING_STATUSES,
)
from app.db.models import (
    GroupEnrollment, GroupSession, GroupType, Hall, PersonalTraining,
    TrainerProfile, TrainerSlot, User,
)
from app.db.session import SessionLocal
from app.services.users import ServiceError

SESSION_STATUS = {
    "planned": "Запланировано",
    "done": "Проведено",
    "cancelled": "Отменено",
}
ENROLL_STATUS = {
    "enrolled": "Записан",
    "attended": "Посетил",
    "no_show": "Не явился",
    "cancelled": "Отменена",
}


@dataclass
class SessionRow:
    id: int
    type_name: str
    trainer_name: str
    hall_name: str
    start_time: datetime
    end_time: datetime
    capacity: int
    enrolled: int
    status: str
    kind: str


def list_sessions(
    date_from: date, date_to: date, trainer_id: int | None = None
) -> list[SessionRow]:
    start = datetime.combine(date_from, time.min)
    end = datetime.combine(date_to, time.max)

    enrolled = (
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
            func.coalesce(enrolled.c.cnt, 0),
        )
        .join(GroupType, GroupSession.group_type_id == GroupType.id)
        .join(Hall, GroupSession.hall_id == Hall.id)
        .join(TrainerProfile, GroupSession.trainer_id == TrainerProfile.id)
        .join(User, TrainerProfile.user_id == User.id)
        .outerjoin(enrolled, enrolled.c.sid == GroupSession.id)
        .where(GroupSession.start_time.between(start, end))
        .order_by(GroupSession.start_time, GroupSession.id)
    )
    if trainer_id:
        stmt = stmt.where(GroupSession.trainer_id == trainer_id)

    with SessionLocal() as s:
        return [
            SessionRow(
                id=g.id, type_name=t.name, trainer_name=u.full_name,
                hall_name=h.name, start_time=g.start_time,
                end_time=g.end_time, capacity=g.capacity,
                enrolled=cnt, status=g.status,
                kind=g.kind,
            )
            for g, t, h, u, cnt in s.execute(stmt)
        ]


@dataclass
class Conflict:
    """Занятость зала или тренера на выбранное время."""
    reason: str
    start: datetime
    end: datetime

    def full(self) -> str:
        return (
            f"{self.reason.capitalize()}: "
            f"{self.start:%d.%m %H:%M}–{self.end:%H:%M}"
        )


def find_conflict(
    s, hall_id: int, trainer_id: int,
    start: datetime, end: datetime, exclude_id: int | None = None,
) -> Conflict | None:
    """Ищет, что мешает поставить занятие. None — время свободно.

    Единственное место, где живёт эта проверка: ей пользуются и ручное
    создание занятия, и перенос шаблона на неделю.
    """
    overlap = and_(
        GroupSession.start_time < end,
        GroupSession.end_time > start,
        GroupSession.status != "cancelled",
    )
    base = select(GroupSession).where(overlap)
    if exclude_id:
        base = base.where(GroupSession.id != exclude_id)

    busy_hall = s.scalar(base.where(GroupSession.hall_id == hall_id).limit(1))
    if busy_hall:
        return Conflict(
            "зал занят", busy_hall.start_time, busy_hall.end_time
        )

    busy_trainer = s.scalar(
        base.where(GroupSession.trainer_id == trainer_id).limit(1)
    )
    if busy_trainer:
        return Conflict(
            "тренер занят", busy_trainer.start_time, busy_trainer.end_time
        )

    busy_slot = s.scalar(
        select(TrainerSlot)
        .join(PersonalTraining, PersonalTraining.slot_id == TrainerSlot.id)
        .where(
            TrainerSlot.trainer_id == trainer_id,
            TrainerSlot.start_time < end,
            TrainerSlot.end_time > start,
            PersonalTraining.status.in_(ACTIVE_TRAINING_STATUSES),
        )
        .limit(1)
    )
    if busy_slot:
        return Conflict(
            "у тренера персональная тренировка",
            busy_slot.start_time, busy_slot.end_time,
        )

    return None


def save_session(actor_id: int, data: dict, session_id: int | None) -> None:
    start: datetime = data["start_time"]
    if start < datetime.now() and session_id is None:
        raise ServiceError("Нельзя создать занятие в прошлом")

    with SessionLocal() as s:
        gtype = s.get(GroupType, data["group_type_id"])
        if gtype is None:
            raise ServiceError("Выберите вид занятия")

        trainer = s.get(TrainerProfile, data["trainer_id"])
        if trainer is None:
            raise ServiceError("Выберите тренера")
        if trainer.is_head:
            raise ServiceError(
                "Главный тренер не ведёт групповые занятия"
            )

        end = start + timedelta(minutes=gtype.duration_minutes)

        hall = s.get(Hall, data["hall_id"])
        if hall is None or not hall.is_group:
            raise ServiceError("Выберите групповой зал")

        capacity = data.get("capacity") or hall.capacity or 1
        if hall.capacity and capacity > hall.capacity:
            raise ServiceError(
                f"Вместимость зала — {hall.capacity} человек"
            )

        conflict = find_conflict(
            s, hall.id, data["trainer_id"], start, end, session_id
        )
        if conflict:
            raise ServiceError(conflict.full())

        if session_id is None:
            obj = GroupSession(
                group_type_id=gtype.id, trainer_id=data["trainer_id"],
                hall_id=hall.id, start_time=start, end_time=end,
                capacity=capacity, status="planned",
            )
            s.add(obj)
            s.flush()
            action = "create"
            text = f"Создано занятие «{gtype.name}» на {start:%d.%m %H:%M}"
        else:
            obj = s.get(GroupSession, session_id)
            if obj is None:
                raise ServiceError("Занятие не найдено")
            booked = s.scalar(
                select(func.count(GroupEnrollment.id)).where(
                    GroupEnrollment.group_session_id == obj.id,
                    GroupEnrollment.status.in_(ACTIVE_ENROLLMENT_STATUSES),
                )
            )
            if capacity < booked:
                raise ServiceError(
                    f"Уже записано {booked} человек, вместимость меньше"
                )
            obj.group_type_id = gtype.id
            obj.trainer_id = data["trainer_id"]
            obj.hall_id = hall.id
            obj.start_time = start
            obj.end_time = end
            obj.capacity = capacity
            action = "update"
            text = f"Изменено занятие «{gtype.name}» на {start:%d.%m %H:%M}"

        log_action(s, actor_id, action, "group_sessions", obj.id, text)
        s.commit()


def check_enrollment_mark(g: GroupSession, status: str) -> None:
    """Можно ли поставить клиенту эту отметку. Правило одно для
    администратора и тренера — раньше у администратора его не было."""
    if g.status == "cancelled":
        raise ServiceError("Занятие отменено")
    if status in ("attended", "no_show") and g.start_time > datetime.now():
        raise ServiceError("Занятие ещё не началось")


def finish_session(s, actor_id: int, g: GroupSession) -> None:
    """Отмечает занятие проведённым, а записанных — пришедшими.

    Общая часть для кнопки «Провести» у администратора и у тренера.
    Коммит делает вызывающий код.
    """
    if g.status == "cancelled":
        raise ServiceError("Занятие отменено")
    if g.status == "done":
        raise ServiceError("Занятие уже проведено")
    if g.start_time > datetime.now():
        raise ServiceError("Занятие ещё не началось")
    g.status = "done"
    s.execute(
        GroupEnrollment.__table__.update()
        .where(
            GroupEnrollment.group_session_id == g.id,
            GroupEnrollment.status == "enrolled",
        )
        .values(status="attended")
    )
    log_action(
        s, actor_id, "update", "group_sessions", g.id,
        "Занятие проведено, посещаемость проставлена",
    )


def set_session_status(actor_id: int, session_id: int, status: str) -> None:
    if status not in ("done", "cancelled"):
        raise ServiceError("Неверный статус занятия")

    with SessionLocal() as s:
        obj = s.get(GroupSession, session_id)
        if obj is None:
            raise ServiceError("Занятие не найдено")

        if status == "done":
            finish_session(s, actor_id, obj)
            s.commit()
            return

        if obj.status == "cancelled":
            raise ServiceError("Занятие уже отменено")
        if obj.status == "done":
            raise ServiceError("Занятие уже проведено — отменить его нельзя")
        # отменить можно только заранее: прошедшее занятие уже попало
        # в посещаемость и отчёты
        if obj.start_time <= datetime.now():
            raise ServiceError(
                "Занятие уже началось — отменить его нельзя"
            )

        s.execute(
            GroupEnrollment.__table__.update()
            .where(
                GroupEnrollment.group_session_id == session_id,
                GroupEnrollment.status == "enrolled",
            )
            .values(status="cancelled")
        )
        obj.status = status
        log_action(
            s, actor_id, "update", "group_sessions", obj.id,
            f"Занятие {SESSION_STATUS[status].lower()}",
        )
        s.commit()


def delete_session(actor_id: int, session_id: int) -> None:
    with SessionLocal() as s:
        obj = s.get(GroupSession, session_id)
        if obj is None:
            raise ServiceError("Занятие не найдено")
        booked = s.scalar(
            select(func.count(GroupEnrollment.id)).where(
                GroupEnrollment.group_session_id == session_id,
                GroupEnrollment.status.in_(ACTIVE_ENROLLMENT_STATUSES),
            )
        )
        if booked:
            raise ServiceError(
                f"На занятие записано {booked} человек. "
                "Отмените занятие вместо удаления"
            )
        s.delete(obj)
        log_action(
            s, actor_id, "delete", "group_sessions", session_id,
            "Удалено занятие",
        )
        s.commit()


@dataclass
class EnrollmentRow:
    id: int
    client_name: str
    phone: str | None
    enrolled_at: datetime
    status: str


def session_enrollments(session_id: int) -> list[EnrollmentRow]:
    stmt = (
        select(GroupEnrollment, User)
        .join(User, GroupEnrollment.client_id == User.id)
        .where(GroupEnrollment.group_session_id == session_id)
        .order_by(GroupEnrollment.enrolled_at, GroupEnrollment.id)
    )
    with SessionLocal() as s:
        return [
            EnrollmentRow(
                id=e.id, client_name=u.full_name, phone=u.phone,
                enrolled_at=e.enrolled_at, status=e.status,
            )
            for e, u in s.execute(stmt)
        ]


def set_enrollment_status(
    actor_id: int, enrollment_id: int, status: str
) -> None:
    with SessionLocal() as s:
        e = s.get(GroupEnrollment, enrollment_id)
        if e is None:
            raise ServiceError("Запись не найдена")
        check_enrollment_mark(s.get(GroupSession, e.group_session_id), status)
        e.status = status
        log_action(
            s, actor_id, "update", "group_enrollments", e.id,
            f"Отметка: {ENROLL_STATUS[status]}",
        )
        s.commit()


def trainers_list() -> list[tuple[int, str]]:
    stmt = (
        select(TrainerProfile, User)
        .join(User, TrainerProfile.user_id == User.id)
        .where(User.is_active.is_(True), TrainerProfile.is_head.is_(False))
        .order_by(User.last_name)
    )
    with SessionLocal() as s:
        return [(p.id, u.full_name) for p, u in s.execute(stmt)]


def group_types_list() -> list[tuple[int, str, int]]:
    stmt = select(GroupType).order_by(GroupType.name)
    with SessionLocal() as s:
        return [(g.id, g.name, g.duration_minutes) for g in s.scalars(stmt)]


def group_halls_list() -> list[tuple[int, str, int | None]]:
    stmt = select(Hall).where(Hall.is_group.is_(True)).order_by(Hall.name)
    with SessionLocal() as s:
        return [(h.id, h.name, h.capacity) for h in s.scalars(stmt)]