from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal

from sqlalchemy import func, select, update

from app.core.audit import log_action
from app.db.models import (
    ClientMembership, MembershipType, Payment, SectionMember, User, Visit,
)
from app.db.session import SessionLocal
from app.services.users import ServiceError


@dataclass
class MembershipRow:
    id: int
    client_id: int
    client_name: str
    type_name: str
    kind: str
    start_date: date
    end_date: date | None
    visits_left: int | None
    status: str
    price: Decimal


def refresh_statuses() -> None:
    """Переводит истёкшие и израсходованные абонементы в нужный статус.

    Статус лежит колонкой и участвует в запросах, поэтому его приходится
    обновлять. Раньше это делалось незаметно, по одной строке, внутри чтения
    списка — теперь вызывается явно и одним запросом на весь набор.
    """
    today = date.today()
    with SessionLocal() as s:
        s.execute(
            update(ClientMembership)
            .where(
                ClientMembership.status == "active",
                ClientMembership.end_date.isnot(None),
                ClientMembership.end_date < today,
            )
            .values(status="expired")
        )
        s.execute(
            update(ClientMembership)
            .where(
                ClientMembership.status == "active",
                ClientMembership.visits_left.isnot(None),
                ClientMembership.visits_left <= 0,
            )
            .values(status="used_up")
        )
        s.commit()


def list_memberships(
    search: str = "", status: str | None = None
) -> list[MembershipRow]:
    stmt = (
        select(ClientMembership, User, MembershipType)
        .join(User, ClientMembership.client_id == User.id)
        .join(
            MembershipType,
            ClientMembership.membership_type_id == MembershipType.id,
        )
        .order_by(
            ClientMembership.created_at.desc(), ClientMembership.id.desc()
        )
    )
    search = search.strip()
    if search:
        pattern = f"%{search}%"
        stmt = stmt.where(User.last_name.ilike(pattern))

    refresh_statuses()

    with SessionLocal() as s:
        result = []
        for m, u, t in s.execute(stmt):
            if status and m.status != status:
                continue
            result.append(MembershipRow(
                id=m.id, client_id=u.id, client_name=u.full_name,
                type_name=t.name, kind=t.kind,
                start_date=m.start_date, end_date=m.end_date,
                visits_left=m.visits_left, status=m.status, price=t.price,
            ))
        return result


def sell_membership(
    actor_id: int, client_id: int, type_id: int,
    start: date, method: str, register_payment: bool,
) -> int:
    refresh_statuses()

    with SessionLocal() as s:
        client = s.get(User, client_id)
        if client is None or client.role != "client":
            raise ServiceError("Выберите клиента")
        if not client.is_active:
            raise ServiceError("Учётная запись клиента заблокирована")

        mtype = s.get(MembershipType, type_id)
        if mtype is None or not mtype.is_active:
            raise ServiceError("Выберите действующий тип абонемента")

        active = s.scalar(
            select(func.count(ClientMembership.id)).where(
                ClientMembership.client_id == client_id,
                ClientMembership.status == "active",
            )
        )
        if active:
            raise ServiceError(
                "У клиента уже есть активный абонемент. "
                "Дождитесь окончания или закройте его"
            )

        if mtype.kind == "unlimited":
            end = start + timedelta(days=mtype.duration_days)
            visits = None
            if end < date.today():
                raise ServiceError(
                    f"С датой начала {start:%d.%m.%Y} абонемент закончился "
                    f"бы {end:%d.%m.%Y}. Проверьте дату"
                )
        else:
            end = None
            visits = mtype.visits_total

        membership = ClientMembership(
            client_id=client_id, membership_type_id=type_id,
            start_date=start, end_date=end, visits_left=visits,
            status="active",
        )
        s.add(membership)
        s.flush()

        if register_payment and mtype.price > 0:
            s.add(Payment(
                client_id=client_id, amount=mtype.price, method=method,
                client_membership_id=membership.id, accepted_by=actor_id,
            ))

        log_action(
            s, actor_id, "create", "client_memberships", membership.id,
            f"Продан абонемент «{mtype.name}» клиенту {client.full_name}",
        )
        s.commit()
        return membership.id


def close_membership(
    actor_id: int, membership_id: int, reason: str = ""
) -> None:
    with SessionLocal() as s:
        m = s.get(ClientMembership, membership_id)
        if m is None:
            raise ServiceError("Абонемент не найден")
        if m.status != "active":
            raise ServiceError("Абонемент уже неактивен")

        client = s.get(User, m.client_id)
        mtype = s.get(MembershipType, m.membership_type_id)

        m.status = "closed"
        m.end_date = date.today()

        details = (
            f"Досрочно закрыт абонемент «{mtype.name}» "
            f"клиента {client.full_name}"
        )
        if reason.strip():
            details += f". Причина: {reason.strip()}"

        log_action(
            s, actor_id, "update", "client_memberships", m.id, details
        )
        s.commit()


# ---------- Регистрация прихода ----------

@dataclass
class AccessInfo:
    client_id: int
    client_name: str
    allowed: bool
    reason: str
    membership_id: int | None
    type_name: str | None
    end_date: date | None
    visits_left: int | None
    in_section: bool
    kind: str | None


def check_access(client_id: int) -> AccessInfo:
    refresh_statuses()

    with SessionLocal() as s:
        client = s.get(User, client_id)
        if client is None:
            raise ServiceError("Клиент не найден")

        section = s.scalar(
            select(SectionMember).where(
                SectionMember.client_id == client_id,
                SectionMember.left_at.is_(None),
            )
        )

        latest = (
            select(ClientMembership)
            .where(ClientMembership.client_id == client_id)
            .order_by(
                ClientMembership.created_at.desc(), ClientMembership.id.desc()
            )
        )
        # действующий абонемент может быть не самым свежим, поэтому сперва
        # ищем именно его; последний нужен только чтобы объяснить отказ
        m = s.scalar(
            latest.where(ClientMembership.status == "active")
        ) or s.scalar(latest)

        base = dict(
            client_id=client_id, client_name=client.full_name,
            in_section=section is not None,
        )

        if not client.is_active:
            return AccessInfo(
                **base, allowed=False, reason="Учётная запись заблокирована",
                membership_id=None, type_name=None, end_date=None,
                visits_left=None, kind=None,
            )

        if m is None:
            return AccessInfo(
                **base, allowed=False, reason="Нет действующего абонемента",
                membership_id=None, type_name=None, end_date=None,
                visits_left=None, kind=None,
            )

        mtype = s.get(MembershipType, m.membership_type_id)

        allowed = False
        if m.status == "active" and m.start_date > date.today():
            reason = f"Абонемент начнёт действовать {m.start_date:%d.%m.%Y}"
        elif m.status == "active":
            allowed = True
            reason = "Доступ разрешён"
        elif m.status == "expired":
            reason = f"Абонемент истёк {m.end_date:%d.%m.%Y}"
        elif m.status == "used_up":
            reason = "Посещения по абонементу израсходованы"
        else:
            reason = "Абонемент закрыт администратором"

        return AccessInfo(
            **base, allowed=allowed, reason=reason,
            membership_id=m.id, type_name=mtype.name,
            end_date=m.end_date, visits_left=m.visits_left, kind=mtype.kind,
        )


def register_visit(actor_id: int, client_id: int) -> str:
    info = check_access(client_id)
    if not info.allowed:
        raise ServiceError(info.reason)

    with SessionLocal() as s:
        m = s.get(ClientMembership, info.membership_id)
        visit = Visit(client_membership_id=m.id, registered_by=actor_id)
        s.add(visit)
        s.flush()

        message = "Посещение зарегистрировано"
        if m.visits_left is not None:
            m.visits_left -= 1
            if m.visits_left <= 0:
                m.status = "used_up"
                message = "Посещение зарегистрировано. Абонемент израсходован"
            else:
                message = (
                    f"Посещение зарегистрировано. "
                    f"Осталось: {m.visits_left}"
                )

        log_action(
            s, actor_id, "create", "visits", visit.id,
            f"Приход клиента {info.client_name}",
        )
        s.commit()
        return message


def visited_today(client_id: int) -> bool:
    """Отмечался ли клиент сегодня — для подтверждения повторного прихода."""
    start = datetime.combine(date.today(), datetime.min.time())
    with SessionLocal() as s:
        return bool(s.scalar(
            select(func.count(Visit.id))
            .join(
                ClientMembership,
                Visit.client_membership_id == ClientMembership.id,
            )
            .where(
                ClientMembership.client_id == client_id,
                Visit.visit_datetime >= start,
            )
        ))


@dataclass
class VisitRow:
    id: int
    client_name: str
    visit_datetime: datetime
    type_name: str


def today_visits() -> list[VisitRow]:
    start = datetime.combine(date.today(), datetime.min.time())
    stmt = (
        select(Visit, User, MembershipType)
        .join(
            ClientMembership,
            Visit.client_membership_id == ClientMembership.id,
        )
        .join(User, ClientMembership.client_id == User.id)
        .join(
            MembershipType,
            ClientMembership.membership_type_id == MembershipType.id,
        )
        .where(Visit.visit_datetime >= start)
        .order_by(Visit.visit_datetime.desc(), Visit.id.desc())
    )
    with SessionLocal() as s:
        return [
            VisitRow(
                id=v.id, client_name=u.full_name,
                visit_datetime=v.visit_datetime, type_name=t.name,
            )
            for v, u, t in s.execute(stmt)
        ]


def list_clients(
    search: str = "",
    only_without_membership: bool = False,
    only_outside_section: bool = False,
) -> list[tuple[int, str]]:
    from app.db.models import SectionMember

    stmt = (
        select(User)
        .where(User.role == "client", User.is_active.is_(True))
        .order_by(User.last_name, User.first_name)
    )
    search = search.strip()
    if search:
        stmt = stmt.where(User.last_name.ilike(f"%{search}%"))

    if only_without_membership:
        busy = (
            select(ClientMembership.client_id)
            .where(ClientMembership.status == "active")
            .scalar_subquery()
        )
        stmt = stmt.where(User.id.notin_(busy))

    if only_outside_section:
        in_section = (
            select(SectionMember.client_id)
            .where(SectionMember.left_at.is_(None))
            .scalar_subquery()
        )
        stmt = stmt.where(User.id.notin_(in_section))

    with SessionLocal() as s:
        return [(u.id, u.full_name) for u in s.scalars(stmt)]

def active_membership_types() -> list[tuple[int, str, str, Decimal]]:
    stmt = (
        select(MembershipType)
        .where(MembershipType.is_active.is_(True))
        .order_by(MembershipType.kind, MembershipType.price)
    )
    with SessionLocal() as s:
        return [
            (m.id, m.name, m.kind, m.price) for m in s.scalars(stmt)
        ]