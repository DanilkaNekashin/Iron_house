from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from sqlalchemy import func, select

from app.core.audit import log_action
from app.core.security import hash_password
from app.db.models import (
    GroupSession, PersonalTraining, ScheduleTemplateItem, TrainerProfile,
    TrainerSlot, User,
)
from app.db.session import SessionLocal
from app.services.users import ServiceError, ensure_no_other_head

PAYMENT_LABELS = {"per_session": "За тренировку", "salary": "Оклад"}


@dataclass
class StaffRow:
    id: int
    user_id: int
    full_name: str
    login: str
    phone: str | None
    specialization: str | None
    experience_years: int | None
    is_head: bool
    payment_type: str
    personal_price: Decimal | None
    club_share: int
    salary: Decimal | None
    hired_at: date | None
    is_active: bool
    sessions_count: int


def list_staff(include_fired: bool = False) -> list[StaffRow]:
    sessions = (
        select(
            GroupSession.trainer_id.label("tid"),
            func.count(GroupSession.id).label("cnt"),
        )
        .group_by(GroupSession.trainer_id)
        .subquery()
    )
    stmt = (
        select(TrainerProfile, User, func.coalesce(sessions.c.cnt, 0))
        .join(User, TrainerProfile.user_id == User.id)
        .outerjoin(sessions, sessions.c.tid == TrainerProfile.id)
        .order_by(
            TrainerProfile.is_head.desc(), User.last_name, TrainerProfile.id
        )
    )
    if not include_fired:
        stmt = stmt.where(User.is_active.is_(True))

    with SessionLocal() as s:
        result = []
        for p, u, cnt in s.execute(stmt):
            result.append(StaffRow(
                id=p.id, user_id=u.id, full_name=u.full_name,
                login=u.login, phone=u.phone,
                specialization=p.specialization,
                experience_years=p.experience_years,
                is_head=p.is_head, payment_type=p.payment_type,
                personal_price=p.personal_price, salary=p.salary,
                club_share=p.club_share,
                hired_at=p.hired_at, is_active=u.is_active,
                sessions_count=cnt,
            ))
        return result


def get_staff(profile_id: int) -> dict:
    with SessionLocal() as s:
        p = s.get(TrainerProfile, profile_id)
        if p is None:
            raise ServiceError("Тренер не найден")
        u = s.get(User, p.user_id)
        return {
            "id": p.id, "user_id": u.id, "login": u.login,
            "last_name": u.last_name, "first_name": u.first_name,
            "middle_name": u.middle_name, "phone": u.phone,
            "email": u.email, "birth_date": u.birth_date,
            "specialization": p.specialization,
            "experience_years": p.experience_years,
            "description": p.description, "is_head": p.is_head,
            "payment_type": p.payment_type,
            "personal_price": p.personal_price, "salary": p.salary,
            "club_share": p.club_share,
            "hired_at": p.hired_at, "is_active": u.is_active,
        }


def hire_trainer(actor_id: int, data: dict, password: str) -> int:
    login_value = data["login"].strip()
    if not login_value:
        raise ServiceError("Укажите логин")
    if len(password) < 4:
        raise ServiceError("Пароль должен быть не короче 4 символов")
    if not data["last_name"].strip() or not data["first_name"].strip():
        raise ServiceError("Укажите фамилию и имя")

    payment_type = data.get("payment_type", "per_session")
    is_head = bool(data.get("is_head"))
    if is_head:
        payment_type = "salary"

    with SessionLocal() as s:
        if s.scalar(select(User).where(User.login == login_value)):
            raise ServiceError(f"Логин «{login_value}» уже занят")

        if is_head:
            ensure_no_other_head(s, exclude_profile_id=None)

        user = User(
            login=login_value, password_hash=hash_password(password),
            role="trainer",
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

        profile = TrainerProfile(
            user_id=user.id,
            specialization=(data.get("specialization") or "").strip() or None,
            experience_years=data.get("experience_years"),
            description=(data.get("description") or "").strip() or None,
            is_head=is_head,
            payment_type=payment_type,
            personal_price=(
                data.get("personal_price")
                if payment_type == "per_session" else None
            ),
            salary=data.get("salary") if payment_type == "salary" else None,
            club_share=data.get("club_share", 40),
            hired_at=data.get("hired_at") or date.today(),
        )
        s.add(profile)
        s.flush()

        log_action(
            s, actor_id, "create", "trainer_profiles", profile.id,
            f"Принят на работу тренер {user.full_name}"
            + (" (главный)" if is_head else ""),
        )
        s.commit()
        return user.id


def update_staff(actor_id: int, profile_id: int, data: dict) -> None:
    payment_type = data.get("payment_type", "per_session")
    is_head = bool(data.get("is_head"))
    if is_head:
        payment_type = "salary"

    with SessionLocal() as s:
        p = s.get(TrainerProfile, profile_id)
        if p is None:
            raise ServiceError("Тренер не найден")
        u = s.get(User, p.user_id)

        if is_head and not p.is_head:
            ensure_no_other_head(s, exclude_profile_id=p.id)
            busy = s.scalar(
                select(func.count(PersonalTraining.id)).where(
                    PersonalTraining.trainer_id == profile_id,
                    PersonalTraining.status == "booked",
                )
            )
            if busy:
                raise ServiceError(
                    "У тренера есть активные персональные тренировки. "
                    "Главный тренер их не проводит"
                )

        u.last_name = data["last_name"].strip()
        u.first_name = data["first_name"].strip()
        u.middle_name = (data.get("middle_name") or "").strip() or None
        u.phone = (data.get("phone") or "").strip() or None
        u.email = (data.get("email") or "").strip() or None
        u.birth_date = data.get("birth_date")

        p.specialization = (data.get("specialization") or "").strip() or None
        p.experience_years = data.get("experience_years")
        p.description = (data.get("description") or "").strip() or None
        p.is_head = is_head
        p.payment_type = payment_type
        if payment_type == "per_session":
            p.personal_price = data.get("personal_price") or Decimal("0")
            p.salary = None
        else:
            p.salary = data.get("salary") or Decimal("0")
            p.personal_price = None
        p.club_share = data.get("club_share", p.club_share)
        p.hired_at = data.get("hired_at") or p.hired_at

        log_action(
            s, actor_id, "update", "trainer_profiles", p.id,
            f"Изменены данные тренера {u.full_name}",
        )
        s.commit()


def fire_trainer(actor_id: int, profile_id: int) -> None:
    with SessionLocal() as s:
        p = s.get(TrainerProfile, profile_id)
        if p is None:
            raise ServiceError("Тренер не найден")
        u = s.get(User, p.user_id)

        if u.id == actor_id:
            raise ServiceError("Нельзя уволить самого себя")

        upcoming = s.scalar(
            select(func.count(GroupSession.id)).where(
                GroupSession.trainer_id == profile_id,
                GroupSession.status == "planned",
            )
        )
        if upcoming:
            raise ServiceError(
                f"У тренера {upcoming} запланированных занятий. "
                "Отмените или переназначьте их"
            )

        booked = s.scalar(
            select(func.count(PersonalTraining.id)).where(
                PersonalTraining.trainer_id == profile_id,
                PersonalTraining.status == "booked",
            )
        )
        if booked:
            raise ServiceError(
                f"У тренера {booked} записей на персональные тренировки. "
                "Отмените их"
            )

        in_template = s.scalar(
            select(func.count(ScheduleTemplateItem.id))
            .where(ScheduleTemplateItem.trainer_id == profile_id)
        )
        if in_template:
            raise ServiceError(
                f"Тренер занят в шаблоне расписания ({in_template} занятий). "
                "Замените его в конструкторе расписания"
            )

        # is_booked поднимается только у заполненного слота, поэтому
        # ориентируемся на сами тренировки — иначе удалим слот со ссылками
        used_slots = select(PersonalTraining.slot_id).scalar_subquery()
        empty_slots = list(s.scalars(
            select(TrainerSlot).where(
                TrainerSlot.trainer_id == profile_id,
                TrainerSlot.id.notin_(used_slots),
            )
        ))
        for slot in empty_slots:
            s.delete(slot)

        u.is_active = False
        p.is_head = False

        log_action(
            s, actor_id, "update", "trainer_profiles", p.id,
            f"Уволен тренер {u.full_name}",
        )
        s.commit()


def rehire_trainer(actor_id: int, profile_id: int) -> None:
    with SessionLocal() as s:
        p = s.get(TrainerProfile, profile_id)
        if p is None:
            raise ServiceError("Тренер не найден")
        u = s.get(User, p.user_id)
        u.is_active = True
        p.hired_at = date.today()
        log_action(
            s, actor_id, "update", "trainer_profiles", p.id,
            f"Восстановлен тренер {u.full_name}",
        )
        s.commit()


def reset_staff_password(
    actor_id: int, profile_id: int, new_password: str
) -> None:
    if len(new_password) < 4:
        raise ServiceError("Пароль должен быть не короче 4 символов")
    with SessionLocal() as s:
        p = s.get(TrainerProfile, profile_id)
        if p is None:
            raise ServiceError("Тренер не найден")
        u = s.get(User, p.user_id)
        u.password_hash = hash_password(new_password)
        log_action(
            s, actor_id, "update", "users", u.id,
            f"Сброшен пароль тренера {u.full_name}",
        )
        s.commit()