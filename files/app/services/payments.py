from dataclasses import dataclass
from datetime import date, datetime, time
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import aliased

from app.core.audit import log_action
from app.core.constants import METHOD_LABELS
from app.db.models import (
    AuditLog, ClientMembership, MembershipType, Payment, User,
)
from app.db.session import SessionLocal
from app.services.users import ServiceError


@dataclass
class PaymentRow:
    id: int
    client_name: str
    amount: Decimal
    method: str
    payment_date: datetime
    target: str
    accepted_by: str | None


def list_payments(
    date_from: date, date_to: date, method: str | None = None
) -> list[PaymentRow]:
    start = datetime.combine(date_from, time.min)
    end = datetime.combine(date_to, time.max)

    acceptor = aliased(User)
    stmt = (
        select(Payment, User, MembershipType.name, acceptor)
        .join(User, Payment.client_id == User.id)
        .outerjoin(
            ClientMembership,
            Payment.client_membership_id == ClientMembership.id,
        )
        .outerjoin(
            MembershipType,
            ClientMembership.membership_type_id == MembershipType.id,
        )
        .outerjoin(acceptor, Payment.accepted_by == acceptor.id)
        .where(Payment.payment_date.between(start, end))
        .order_by(Payment.payment_date.desc(), Payment.id.desc())
    )
    if method:
        stmt = stmt.where(Payment.method == method)

    with SessionLocal() as s:
        result = []
        for p, u, type_name, acc in s.execute(stmt):
            if p.client_membership_id:
                target = (
                    f"Абонемент: {type_name}" if type_name else "Абонемент"
                )
            elif p.personal_training_id:
                target = "Персональная тренировка"
            else:
                target = "—"
            result.append(PaymentRow(
                id=p.id, client_name=u.full_name, amount=p.amount,
                method=METHOD_LABELS.get(p.method, p.method),
                payment_date=p.payment_date, target=target,
                accepted_by=acc.full_name if acc else None,
            ))
        return result


def payments_total(date_from: date, date_to: date) -> dict:
    start = datetime.combine(date_from, time.min)
    end = datetime.combine(date_to, time.max)
    with SessionLocal() as s:
        total = s.scalar(
            select(func.coalesce(func.sum(Payment.amount), 0))
            .where(Payment.payment_date.between(start, end))
        )
        by_method = dict(
            s.execute(
                select(Payment.method, func.sum(Payment.amount))
                .where(Payment.payment_date.between(start, end))
                .group_by(Payment.method)
            ).all()
        )
        count = s.scalar(
            select(func.count(Payment.id))
            .where(Payment.payment_date.between(start, end))
        )
    return {"total": total, "count": count, "by_method": by_method}


def cancel_payment(actor_id: int, payment_id: int) -> None:
    with SessionLocal() as s:
        p = s.get(Payment, payment_id)
        if p is None:
            raise ServiceError("Оплата не найдена")
        client = s.get(User, p.client_id)
        amount = p.amount
        s.delete(p)
        log_action(
            s, actor_id, "delete", "payments", payment_id,
            f"Отменена оплата {amount} ₽ от {client.full_name}",
        )
        s.commit()


# ---------- Журнал действий ----------

@dataclass
class AuditRow:
    id: int
    user_name: str | None
    action: str
    table_name: str | None
    details: str | None
    created_at: datetime


ACTION_LABELS = {
    "create": "Создание", "update": "Изменение",
    "delete": "Удаление", "login": "Вход",
}


def list_audit(
    date_from: date, date_to: date, action: str | None = None, limit: int = 500
) -> list[AuditRow]:
    start = datetime.combine(date_from, time.min)
    end = datetime.combine(date_to, time.max)

    stmt = (
        select(AuditLog, User)
        .outerjoin(User, AuditLog.user_id == User.id)
        .where(AuditLog.created_at.between(start, end))
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .limit(limit)
    )
    if action:
        stmt = stmt.where(AuditLog.action == action)

    with SessionLocal() as s:
        return [
            AuditRow(
                id=a.id, user_name=u.full_name if u else None,
                action=ACTION_LABELS.get(a.action, a.action),
                table_name=a.table_name, details=a.details,
                created_at=a.created_at,
            )
            for a, u in s.execute(stmt)
        ]