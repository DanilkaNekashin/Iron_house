from sqlalchemy.orm import Session

from app.db.models import AuditLog


def log_action(
    session: Session,
    user_id: int | None,
    action: str,
    table_name: str | None = None,
    record_id: int | None = None,
    details: str | None = None,
) -> None:
    """Записывает действие в журнал. Коммит делает вызывающий код."""
    session.add(AuditLog(
        user_id=user_id,
        action=action,
        table_name=table_name,
        record_id=record_id,
        details=details,
    ))