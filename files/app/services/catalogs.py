from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import func, select

from app.core.audit import log_action
from app.db.models import (
    ClientMembership, GroupSession, GroupType, Hall, MembershipType,
    ScheduleTemplateItem,
)
from app.db.session import SessionLocal
from app.services.users import ServiceError

KIND_LABELS = {"unlimited": "Безлимит", "visits": "По посещениям"}


# ---------- Типы абонементов ----------

@dataclass
class MembershipTypeRow:
    id: int
    name: str
    kind: str
    duration_days: int | None
    visits_total: int | None
    price: Decimal
    is_active: bool
    sold_count: int


def list_membership_types(only_active: bool = False) -> list[MembershipTypeRow]:
    stmt = (
        select(
            MembershipType,
            func.count(ClientMembership.id).label("sold"),
        )
        .outerjoin(
            ClientMembership,
            ClientMembership.membership_type_id == MembershipType.id,
        )
        .group_by(MembershipType.id)
        .order_by(MembershipType.kind, MembershipType.price)
    )
    if only_active:
        stmt = stmt.where(MembershipType.is_active.is_(True))

    with SessionLocal() as s:
        return [
            MembershipTypeRow(
                id=m.id, name=m.name, kind=m.kind,
                duration_days=m.duration_days, visits_total=m.visits_total,
                price=m.price, is_active=m.is_active, sold_count=sold,
            )
            for m, sold in s.execute(stmt)
        ]


def save_membership_type(actor_id: int, data: dict, type_id: int | None) -> None:
    name = data["name"].strip()
    if not name:
        raise ServiceError("Укажите название")

    kind = data["kind"]
    duration = data.get("duration_days")
    visits = data.get("visits_total")

    if kind == "unlimited":
        if not duration or duration <= 0:
            raise ServiceError("Для безлимита укажите срок действия в днях")
        visits = None
    else:
        if not visits or visits <= 0:
            raise ServiceError("Укажите количество посещений")
        duration = None

    with SessionLocal() as s:
        dup = s.scalar(
            select(MembershipType).where(MembershipType.name == name)
        )
        if dup and dup.id != type_id:
            raise ServiceError(f"Тип «{name}» уже существует")

        if type_id is None:
            obj = MembershipType(
                name=name, kind=kind, duration_days=duration,
                visits_total=visits, price=data["price"], is_active=True,
            )
            s.add(obj)
            s.flush()
            action, text = "create", f"Создан тип абонемента «{name}»"
        else:
            obj = s.get(MembershipType, type_id)
            if obj is None:
                raise ServiceError("Тип абонемента не найден")
            if obj.kind != kind:
                sold = s.scalar(
                    select(func.count(ClientMembership.id))
                    .where(ClientMembership.membership_type_id == type_id)
                )
                if sold:
                    raise ServiceError(
                        f"По этому типу уже продано абонементов: {sold}. "
                        "Вид менять нельзя — создайте новый тип"
                    )
            obj.name = name
            obj.kind = kind
            obj.duration_days = duration
            obj.visits_total = visits
            obj.price = data["price"]
            action, text = "update", f"Изменён тип абонемента «{name}»"

        log_action(s, actor_id, action, "membership_types", obj.id, text)
        s.commit()


def toggle_membership_type(actor_id: int, type_id: int) -> bool:
    with SessionLocal() as s:
        obj = s.get(MembershipType, type_id)
        if obj is None:
            raise ServiceError("Тип абонемента не найден")
        obj.is_active = not obj.is_active
        state = "включён" if obj.is_active else "отключён"
        log_action(
            s, actor_id, "update", "membership_types", obj.id,
            f"Тип абонемента «{obj.name}» {state}",
        )
        s.commit()
        return obj.is_active


# ---------- Залы ----------

@dataclass
class HallRow:
    id: int
    name: str
    capacity: int | None
    is_group: bool
    sessions_count: int


def list_halls(only_group: bool = False) -> list[HallRow]:
    stmt = (
        select(Hall, func.count(GroupSession.id))
        .outerjoin(GroupSession, GroupSession.hall_id == Hall.id)
        .group_by(Hall.id)
        .order_by(Hall.name)
    )
    if only_group:
        stmt = stmt.where(Hall.is_group.is_(True))

    with SessionLocal() as s:
        return [
            HallRow(
                id=h.id, name=h.name, capacity=h.capacity,
                is_group=h.is_group, sessions_count=cnt,
            )
            for h, cnt in s.execute(stmt)
        ]


def save_hall(actor_id: int, data: dict, hall_id: int | None) -> None:
    name = data["name"].strip()
    if not name:
        raise ServiceError("Укажите название зала")
    if data["is_group"] and not data.get("capacity"):
        raise ServiceError("Для группового зала укажите вместимость")

    with SessionLocal() as s:
        dup = s.scalar(select(Hall).where(Hall.name == name))
        if dup and dup.id != hall_id:
            raise ServiceError(f"Зал «{name}» уже существует")

        if hall_id is None:
            obj = Hall(
                name=name, capacity=data.get("capacity"),
                is_group=data["is_group"],
            )
            s.add(obj)
            s.flush()
            action, text = "create", f"Создан зал «{name}»"
        else:
            obj = s.get(Hall, hall_id)
            if obj is None:
                raise ServiceError("Зал не найден")
            obj.name = name
            obj.capacity = data.get("capacity")
            obj.is_group = data["is_group"]
            action, text = "update", f"Изменён зал «{name}»"

        log_action(s, actor_id, action, "halls", obj.id, text)
        s.commit()


def delete_hall(actor_id: int, hall_id: int) -> None:
    with SessionLocal() as s:
        obj = s.get(Hall, hall_id)
        if obj is None:
            raise ServiceError("Зал не найден")
        used = s.scalar(
            select(func.count(GroupSession.id))
            .where(GroupSession.hall_id == hall_id)
        )
        if used:
            raise ServiceError(
                f"Зал используется в расписании ({used} занятий). "
                "Удаление невозможно"
            )
        in_template = s.scalar(
            select(func.count(ScheduleTemplateItem.id))
            .where(ScheduleTemplateItem.hall_id == hall_id)
        )
        if in_template:
            raise ServiceError(
                f"Зал занят в шаблоне расписания ({in_template} занятий). "
                "Уберите его из конструктора расписания"
            )
        name = obj.name
        s.delete(obj)
        log_action(
            s, actor_id, "delete", "halls", hall_id, f"Удалён зал «{name}»"
        )
        s.commit()


# ---------- Виды занятий ----------

@dataclass
class GroupTypeRow:
    id: int
    name: str
    duration_minutes: int
    description: str | None
    sessions_count: int


def list_group_types() -> list[GroupTypeRow]:
    stmt = (
        select(GroupType, func.count(GroupSession.id))
        .outerjoin(GroupSession, GroupSession.group_type_id == GroupType.id)
        .group_by(GroupType.id)
        .order_by(GroupType.name)
    )
    with SessionLocal() as s:
        return [
            GroupTypeRow(
                id=g.id, name=g.name,
                duration_minutes=g.duration_minutes,
                description=g.description, sessions_count=cnt,
            )
            for g, cnt in s.execute(stmt)
        ]


def save_group_type(actor_id: int, data: dict, type_id: int | None) -> None:
    name = data["name"].strip()
    if not name:
        raise ServiceError("Укажите название")
    if data["duration_minutes"] <= 0:
        raise ServiceError("Длительность должна быть больше нуля")

    with SessionLocal() as s:
        dup = s.scalar(select(GroupType).where(GroupType.name == name))
        if dup and dup.id != type_id:
            raise ServiceError(f"Вид занятия «{name}» уже существует")

        if type_id is None:
            obj = GroupType(
                name=name,
                duration_minutes=data["duration_minutes"],
                description=(data.get("description") or "").strip() or None,
            )
            s.add(obj)
            s.flush()
            action, text = "create", f"Создан вид занятия «{name}»"
        else:
            obj = s.get(GroupType, type_id)
            if obj is None:
                raise ServiceError("Вид занятия не найден")
            obj.name = name
            obj.duration_minutes = data["duration_minutes"]
            obj.description = (data.get("description") or "").strip() or None
            action, text = "update", f"Изменён вид занятия «{name}»"

        log_action(s, actor_id, action, "group_types", obj.id, text)
        s.commit()


def delete_group_type(actor_id: int, type_id: int) -> None:
    with SessionLocal() as s:
        obj = s.get(GroupType, type_id)
        if obj is None:
            raise ServiceError("Вид занятия не найден")
        used = s.scalar(
            select(func.count(GroupSession.id))
            .where(GroupSession.group_type_id == type_id)
        )
        if used:
            raise ServiceError(
                f"Вид занятия используется в расписании ({used} занятий). "
                "Удаление невозможно"
            )
        in_template = s.scalar(
            select(func.count(ScheduleTemplateItem.id))
            .where(ScheduleTemplateItem.group_type_id == type_id)
        )
        if in_template:
            raise ServiceError(
                f"Вид занятия стоит в шаблоне расписания "
                f"({in_template} занятий). "
                "Уберите его из конструктора расписания"
            )
        name = obj.name
        s.delete(obj)
        log_action(
            s, actor_id, "delete", "group_types", type_id,
            f"Удалён вид занятия «{name}»",
        )
        s.commit()