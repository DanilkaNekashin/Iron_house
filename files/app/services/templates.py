from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from sqlalchemy import select

from app.core.audit import log_action
from app.db.models import (
    GroupSession, GroupType, Hall, ScheduleTemplateItem, TrainerProfile, User,
)
from app.db.session import SessionLocal
from app.services.schedule import find_conflict
from app.services.users import ServiceError

WEEKDAYS = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
HOURS = list(range(7, 23))          # 07:00 … 22:00 — 16 строк сетки


@dataclass
class TemplateCell:
    weekday: int
    start_time: time
    group_type_id: int
    type_name: str
    duration: int
    trainer_id: int
    trainer_name: str
    hall_id: int
    hall_name: str
    capacity: int

    @property
    def end_time(self) -> time:
        dt = datetime.combine(date.today(), self.start_time)
        return (dt + timedelta(minutes=self.duration)).time()

    def label(self) -> str:
        parts = self.trainer_name.split()
        short = parts[0] if parts else ""
        return f"{self.type_name}\n{short}"


def load_template() -> list[TemplateCell]:
    """Читает сохранённый шаблон из базы."""
    stmt = (
        select(ScheduleTemplateItem, GroupType, Hall, User)
        .join(GroupType, ScheduleTemplateItem.group_type_id == GroupType.id)
        .join(Hall, ScheduleTemplateItem.hall_id == Hall.id)
        .join(
            TrainerProfile,
            ScheduleTemplateItem.trainer_id == TrainerProfile.id,
        )
        .join(User, TrainerProfile.user_id == User.id)
        .order_by(ScheduleTemplateItem.weekday,
                  ScheduleTemplateItem.start_time)
    )
    with SessionLocal() as s:
        return [
            TemplateCell(
                weekday=item.weekday, start_time=item.start_time,
                group_type_id=t.id, type_name=t.name,
                duration=t.duration_minutes,
                trainer_id=item.trainer_id, trainer_name=u.full_name,
                hall_id=h.id, hall_name=h.name, capacity=item.capacity,
            )
            for item, t, h, u in s.execute(stmt)
        ]


def save_template(actor_id: int, cells: list[TemplateCell]) -> None:
    """Перезаписывает шаблон целиком."""
    with SessionLocal() as s:
        s.query(ScheduleTemplateItem).delete()
        for c in cells:
            s.add(ScheduleTemplateItem(
                weekday=c.weekday, start_time=c.start_time,
                group_type_id=c.group_type_id, trainer_id=c.trainer_id,
                hall_id=c.hall_id, capacity=c.capacity,
            ))
        log_action(
            s, actor_id, "update", "schedule_template_items", None,
            f"Сохранён шаблон расписания, занятий: {len(cells)}",
        )
        s.commit()


@dataclass
class ApplyResult:
    created: int
    skipped: int
    conflicts: list[str]


def apply_template(
    actor_id: int, cells: list[TemplateCell], monday: date
) -> ApplyResult:
    """Переносит шаблон в реальное расписание на указанную неделю."""
    if not cells:
        raise ServiceError("Шаблон пуст — нечего переносить")

    created = 0
    skipped = 0
    conflicts: list[str] = []

    with SessionLocal() as s:
        for c in sorted(cells, key=lambda x: (x.weekday, x.start_time)):
            day = monday + timedelta(days=c.weekday)
            start = datetime.combine(day, c.start_time)
            end = start + timedelta(minutes=c.duration)
            where = f"{WEEKDAYS[c.weekday]} {c.start_time:%H:%M} {c.type_name}"

            same = s.scalar(
                select(GroupSession).where(
                    GroupSession.group_type_id == c.group_type_id,
                    GroupSession.trainer_id == c.trainer_id,
                    GroupSession.start_time == start,
                )
            )
            if same:
                skipped += 1
                continue

            conflict = find_conflict(
                s, c.hall_id, c.trainer_id, start, end
            )
            if conflict:
                conflicts.append(f"{where}: {conflict.reason}")
                continue

            s.add(GroupSession(
                group_type_id=c.group_type_id, trainer_id=c.trainer_id,
                hall_id=c.hall_id, start_time=start, end_time=end,
                capacity=c.capacity, kind="regular", status="planned",
            ))
            created += 1

        log_action(
            s, actor_id, "create", "group_sessions", None,
            f"Расписание на неделю с {monday:%d.%m.%Y}: "
            f"создано {created}, пропущено {skipped}, "
            f"конфликтов {len(conflicts)}",
        )
        s.commit()

    return ApplyResult(created=created, skipped=skipped, conflicts=conflicts)


def group_types_for_blocks() -> list[tuple[int, str, int]]:
    """Кубики для палитры."""
    with SessionLocal() as s:
        return [
            (g.id, g.name, g.duration_minutes)
            for g in s.scalars(select(GroupType).order_by(GroupType.name))
        ]


def group_trainers() -> list[tuple[int, str]]:
    """Тренеры, которые могут вести групповые занятия."""
    stmt = (
        select(TrainerProfile, User)
        .join(User, TrainerProfile.user_id == User.id)
        .where(
            User.is_active.is_(True),
            TrainerProfile.is_head.is_(False),
        )
        .order_by(User.last_name)
    )
    with SessionLocal() as s:
        return [(p.id, u.full_name) for p, u in s.execute(stmt)]


def default_group_hall() -> tuple[int, str, int] | None:
    stmt = select(Hall).where(Hall.is_group.is_(True)).order_by(Hall.id)
    with SessionLocal() as s:
        h = s.scalar(stmt)
        return (h.id, h.name, h.capacity or 30) if h else None