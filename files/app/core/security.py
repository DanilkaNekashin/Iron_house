import bcrypt


def hash_password(password: str) -> str:
    """Возвращает bcrypt-хеш пароля со случайной солью."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    """Проверяет соответствие пароля сохранённому хешу."""
    try:
        return bcrypt.checkpw(
            password.encode("utf-8"), password_hash.encode("utf-8")
        )
    except ValueError:
        return False