from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from sqlalchemy import or_, select

from app.core.audit import log_action
from app.core.security import hash_password
from app.db.models import TrainerProfile, User
from app.db.session import SessionLocal


class ServiceError(Exception):
    pass


@dataclass
class UserRow:
    id: int
    login: str
    full_name: str
    role: str
    phone: str | None
    email: str | None
    is_active: bool


ROLE_LABELS = {
    "admin": "Администратор",
    "trainer": "Тренер",
    "client": "Клиент",
}


def ensure_no_other_head(s, exclude_profile_id: int | None) -> None:
    """Главный тренер в системе только один — ограничение uq_single_head_trainer."""
    stmt = select(TrainerProfile).where(TrainerProfile.is_head.is_(True))
    if exclude_profile_id is not None:
        stmt = stmt.where(TrainerProfile.id != exclude_profile_id)
    if s.scalar(stmt):
        raise ServiceError(
            "Главный тренер уже назначен. Сначала снимите текущего"
        )


def list_users(
    search: str = "", role: str | None = None, only_active: bool = False
) -> list[UserRow]:
    stmt = select(User)

    if role:
        stmt = stmt.where(User.role == role)
    if only_active:
        stmt = stmt.where(User.is_active.is_(True))

    search = search.strip()
    if search:
        pattern = f"%{search}%"
        stmt = stmt.where(or_(
            User.last_name.ilike(pattern),
            User.first_name.ilike(pattern),
            User.login.ilike(pattern),
            User.phone.ilike(pattern),
        ))

    stmt = stmt.order_by(User.last_name, User.first_name)

    with SessionLocal() as s:
        return [
            UserRow(
                id=u.id,
                login=u.login,
                full_name=u.full_name,
                role=ROLE_LABELS.get(u.role, u.role),
                phone=u.phone,
                email=u.email,
                is_active=u.is_active,
            )
            for u in s.scalars(stmt)
        ]


def get_user(user_id: int) -> dict:
    with SessionLocal() as s:
        u = s.get(User, user_id)
        if u is None:
            raise ServiceError("Пользователь не найден")
        data = {
            "id": u.id,
            "login": u.login,
            "role": u.role,
            "last_name": u.last_name,
            "first_name": u.first_name,
            "middle_name": u.middle_name,
            "phone": u.phone,
            "email": u.email,
            "birth_date": u.birth_date,
            "is_active": u.is_active,
            "profile": None,
        }
        if u.role == "trainer":
            p = s.scalar(
                select(TrainerProfile).where(TrainerProfile.user_id == u.id)
            )
            if p:
                data["profile"] = {
                    "specialization": p.specialization,
                    "experience_years": p.experience_years,
                    "is_head": p.is_head,
                    "payment_type": p.payment_type,
                    "personal_price": p.personal_price,
                    "salary": p.salary,
                    "hired_at": p.hired_at,
                }
        return data


def create_user(actor_id: int, data: dict, password: str) -> int:
    login_value = data["login"].strip()
    if not login_value:
        raise ServiceError("Логин обязателен")
    if len(password) < 4:
        raise ServiceError("Пароль должен быть не короче 4 символов")

    with SessionLocal() as s:
        if s.scalar(select(User).where(User.login == login_value)):
            raise ServiceError(f"Логин «{login_value}» уже занят")

        user = User(
            login=login_value,
            password_hash=hash_password(password),
            role=data["role"],
            last_name=data["last_name"].strip(),
            first_name=data["first_name"].strip(),
            middle_name=(data.get("middle_name") or "").strip() or None,
            phone=(data.get("phone") or "").strip() or None,
            email=(data.get("email") or "").strip() or None,
            birth_date=data.get("birth_date"),
            is_active=True,
        )
        s.add(user)
        s.flush()

        if data["role"] == "trainer":
            p = data.get("profile") or {}
            payment_type = p.get("payment_type", "per_session")
            if p.get("is_head"):
                ensure_no_other_head(s, exclude_profile_id=None)
            s.add(TrainerProfile(
                user_id=user.id,
                specialization=(p.get("specialization") or "").strip() or None,
                experience_years=p.get("experience_years"),
                is_head=bool(p.get("is_head")),
                payment_type=payment_type,
                personal_price=(
                    p.get("personal_price")
                    if payment_type == "per_session" else None
                ),
                salary=p.get("salary") if payment_type == "salary" else None,
                hired_at=p.get("hired_at") or date.today(),
            ))

        log_action(
            s, actor_id, "create", "users", user.id,
            f"Создан пользователь {login_value} ({data['role']})",
        )
        s.commit()
        return user.id


def update_user(actor_id: int, user_id: int, data: dict) -> None:
    with SessionLocal() as s:
        u = s.get(User, user_id)
        if u is None:
            raise ServiceError("Пользователь не найден")

        u.last_name = data["last_name"].strip()
        u.first_name = data["first_name"].strip()
        u.middle_name = (data.get("middle_name") or "").strip() or None
        u.phone = (data.get("phone") or "").strip() or None
        u.email = (data.get("email") or "").strip() or None
        u.birth_date = data.get("birth_date")

        if u.role == "trainer":
            p = s.scalar(
                select(TrainerProfile).where(TrainerProfile.user_id == u.id)
            )
            d = data.get("profile") or {}
            if p:
                p.specialization = (
                    (d.get("specialization") or "").strip() or None
                )
                p.experience_years = d.get("experience_years")
                if d.get("is_head"):
                    ensure_no_other_head(s, exclude_profile_id=p.id)
                p.is_head = bool(d.get("is_head"))
                p.payment_type = d.get("payment_type", p.payment_type)
                if p.payment_type == "per_session":
                    p.personal_price = d.get("personal_price") or Decimal("0")
                    p.salary = None
                else:
                    p.salary = d.get("salary") or Decimal("0")
                    p.personal_price = None
                p.hired_at = d.get("hired_at") or p.hired_at

        log_action(
            s, actor_id, "update", "users", u.id,
            f"Изменён пользователь {u.login}",
        )
        s.commit()


def toggle_active(actor_id: int, user_id: int) -> bool:
    with SessionLocal() as s:
        u = s.get(User, user_id)
        if u is None:
            raise ServiceError("Пользователь не найден")
        if u.id == actor_id:
            raise ServiceError("Нельзя заблокировать собственную учётную запись")

        u.is_active = not u.is_active
        state = "разблокирован" if u.is_active else "заблокирован"
        log_action(
            s, actor_id, "update", "users", u.id,
            f"Пользователь {u.login} {state}",
        )
        s.commit()
        return u.is_active


def reset_password(actor_id: int, user_id: int, new_password: str) -> None:
    if len(new_password) < 4:
        raise ServiceError("Пароль должен быть не короче 4 символов")
    with SessionLocal() as s:
        u = s.get(User, user_id)
        if u is None:
            raise ServiceError("Пользователь не найден")
        u.password_hash = hash_password(new_password)
        log_action(
            s, actor_id, "update", "users", u.id,
            f"Сброшен пароль пользователя {u.login}",
        )
        s.commit()