from dataclasses import dataclass

from sqlalchemy import select

from app.core.security import verify_password
from app.db.models import TrainerProfile, User
from app.db.session import SessionLocal


@dataclass
class CurrentUser:
    """Данные вошедшего пользователя, живут всё время сессии."""
    id: int
    login: str
    role: str
    full_name: str
    trainer_profile_id: int | None = None
    is_head_trainer: bool = False


class AuthError(Exception):
    pass


def login(login_value: str, password: str) -> CurrentUser:
    login_value = login_value.strip()
    if not login_value or not password:
        raise AuthError("Введите логин и пароль")

    with SessionLocal() as s:
        user = s.scalar(select(User).where(User.login == login_value))

        if user is None or not verify_password(password, user.password_hash):
            raise AuthError("Неверный логин или пароль")

        if not user.is_active:
            raise AuthError("Учётная запись заблокирована")

        profile_id = None
        is_head = False
        if user.role == "trainer":
            profile = s.scalar(
                select(TrainerProfile).where(TrainerProfile.user_id == user.id)
            )
            if profile is None:
                raise AuthError("Профиль тренера не найден. Обратитесь к администратору")
            profile_id = profile.id
            is_head = profile.is_head

        return CurrentUser(
            id=user.id,
            login=user.login,
            role=user.role,
            full_name=user.full_name,
            trainer_profile_id=profile_id,
            is_head_trainer=is_head,
        )