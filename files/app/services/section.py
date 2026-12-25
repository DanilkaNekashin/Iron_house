from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from sqlalchemy import func, select

from app.core.audit import log_action
from app.db.models import SectionAttendance, SectionMember, SectionRecord, User
from app.db.session import SessionLocal
from app.services.users import ServiceError

PARTS = ["morning", "evening"]
PART_LABELS = {
    "morning": "Утро  09:00 – 12:00",
    "evening": "Вечер  17:00 – 20:00",
}
PART_HOURS = {"morning": 9, "evening": 17}
WEEKDAYS = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]


@dataclass
class SectionMemberRow:
    id: int
    client_id: int
    full_name: str
    phone: str | None
    joined_at: date
    left_at: date | None
    added_by_name: str | None
    note: str | None
    total_sessions: int
    month_sessions: int
    attendance_rate: int
    gender: str
    weight_class: str | None
    snatch: int | None
    clean_and_jerk: int | None
    total: int | None
    rank_code: str | None


def _possible_sessions(start: date, end: date) -> int:
    """Сколько тренировок прошло за период: по две в день."""
    if end < start:
        return 0
    today = date.today()
    now = datetime.now()

    total = 0
    day = start
    while day <= end:
        if day < today:
            total += 2
        elif day == today:
            if now.hour >= PART_HOURS["morning"]:
                total += 1
            if now.hour >= PART_HOURS["evening"]:
                total += 1
        day += timedelta(days=1)
    return total


def list_members(include_left: bool = False) -> list[SectionMemberRow]:
    stmt = (
        select(SectionMember, User)
        .join(User, SectionMember.client_id == User.id)
        .order_by(SectionMember.joined_at.desc(), SectionMember.id.desc())
    )
    if not include_left:
        stmt = stmt.where(SectionMember.left_at.is_(None))

    today = date.today()
    month_ago = today - timedelta(days=30)

    with SessionLocal() as s:
        result = []
        rows = list(s.execute(stmt))
        member_ids = [m.id for m, _ in rows]
        adder_ids = {m.added_by for m, _ in rows if m.added_by}

        adders = {
            x.id: x for x in s.scalars(
                select(User).where(User.id.in_(adder_ids))
            )
        } if adder_ids else {}

        marks: dict[int, list[date]] = defaultdict(list)
        last_record: dict[int, SectionRecord] = {}
        if member_ids:
            for member_id, session_date in s.execute(
                select(
                    SectionAttendance.member_id,
                    SectionAttendance.session_date,
                ).where(SectionAttendance.member_id.in_(member_ids))
            ):
                marks[member_id].append(session_date)

            for r in s.scalars(
                select(SectionRecord)
                .where(SectionRecord.member_id.in_(member_ids))
                .order_by(
                    SectionRecord.record_date.desc(), SectionRecord.id.desc()
                )
            ):
                last_record.setdefault(r.member_id, r)

        for m, u in rows:
            adder = adders.get(m.added_by)
            period_end = m.left_at or today

            # считаем только отметки текущего членства: у вернувшегося
            # в секцию иначе накопится процент выше 100
            in_period = [
                d for d in marks[m.id] if m.joined_at <= d <= period_end
            ]
            total = len(in_period)
            month = sum(1 for d in in_period if d >= month_ago)

            possible = _possible_sessions(m.joined_at, period_end)
            rate = round(total / possible * 100) if possible else 0

            last = last_record.get(m.id)

            result.append(SectionMemberRow(
                id=m.id, client_id=u.id, full_name=u.full_name,
                phone=u.phone, joined_at=m.joined_at, left_at=m.left_at,
                added_by_name=adder.full_name if adder else None,
                note=m.note, total_sessions=total,
                month_sessions=month, attendance_rate=rate,
                gender=m.gender,
                weight_class=last.weight_class if last else None,
                snatch=last.snatch if last else None,
                clean_and_jerk=last.clean_and_jerk if last else None,
                total=(last.snatch + last.clean_and_jerk) if last else None,
                rank_code=last.rank_code if last else None,
            ))
        return result


def add_member(
    actor_id: int, client_id: int, joined_at: date,
    note: str, gender: str = "male",
) -> None:
    if joined_at > date.today():
        raise ServiceError("Нельзя принять в секцию будущей датой")

    with SessionLocal() as s:
        client = s.get(User, client_id)
        if client is None or client.role != "client":
            raise ServiceError("Выберите клиента")

        existing = s.scalar(
            select(SectionMember).where(SectionMember.client_id == client_id)
        )
        if existing:
            if existing.left_at is None:
                raise ServiceError("Клиент уже состоит в секции")
            existing.left_at = None
            existing.joined_at = joined_at
            existing.note = note.strip() or None
            existing.added_by = actor_id
            existing.gender = gender
            log_action(
                s, actor_id, "update", "section_members", existing.id,
                f"{client.full_name} возвращён в секцию ТА",
            )
        else:
            obj = SectionMember(
                client_id=client_id, joined_at=joined_at,
                gender=gender, added_by=actor_id,
                note=note.strip() or None,
            )
            s.add(obj)
            s.flush()
            log_action(
                s, actor_id, "create", "section_members", obj.id,
                f"{client.full_name} принят в секцию ТА",
            )
        s.commit()


def remove_member(actor_id: int, member_id: int) -> None:
    with SessionLocal() as s:
        m = s.get(SectionMember, member_id)
        if m is None:
            raise ServiceError("Запись не найдена")
        if m.left_at is not None:
            raise ServiceError("Клиент уже выбыл из секции")
        m.left_at = date.today()
        client = s.get(User, m.client_id)
        log_action(
            s, actor_id, "update", "section_members", m.id,
            f"{client.full_name} выбыл из секции ТА",
        )
        s.commit()


# ---------- Журнал посещений ----------

@dataclass
class JournalWeek:
    marks: set[tuple[date, str]]
    week_attended: int
    week_possible: int
    total_attended: int
    total_possible: int
    joined_at: date
    left_at: date | None


def week_journal(member_id: int, monday: date) -> JournalWeek:
    sunday = monday + timedelta(days=6)

    with SessionLocal() as s:
        m = s.get(SectionMember, member_id)
        if m is None:
            raise ServiceError("Спортсмен не найден")

        rows = s.scalars(
            select(SectionAttendance).where(
                SectionAttendance.member_id == member_id,
                SectionAttendance.session_date.between(monday, sunday),
            )
        )
        marks = {(r.session_date, r.session_part) for r in rows}

        period_end = m.left_at or date.today()
        week_start = max(monday, m.joined_at)
        week_end = min(sunday, period_end)

        # окно то же, что и у знаменателя, иначе процент разъезжается
        total = s.scalar(
            select(func.count(SectionAttendance.id))
            .where(
                SectionAttendance.member_id == member_id,
                SectionAttendance.session_date.between(
                    m.joined_at, period_end
                ),
            )
        ) or 0

        return JournalWeek(
            marks=marks,
            week_attended=len(marks),
            week_possible=_possible_sessions(week_start, week_end),
            total_attended=total,
            total_possible=_possible_sessions(m.joined_at, period_end),
            joined_at=m.joined_at,
            left_at=m.left_at,
        )


def is_markable(member: JournalWeek, day: date, part: str) -> bool:
    """Можно ли отметить эту тренировку."""
    today = date.today()
    if day > today:
        return False
    if day == today and datetime.now().hour < PART_HOURS[part]:
        return False
    if day < member.joined_at:
        return False
    if member.left_at and day > member.left_at:
        return False
    return True


def toggle_attendance(
    actor_id: int, member_id: int, day: date, part: str
) -> bool:
    """Ставит или снимает отметку. Возвращает новое состояние."""
    if part not in PARTS:
        raise ServiceError("Неверная тренировка")

    today = date.today()
    if day > today:
        raise ServiceError("Нельзя отмечать будущие тренировки")
    if day == today and datetime.now().hour < PART_HOURS[part]:
        raise ServiceError("Тренировка ещё не началась")

    with SessionLocal() as s:
        m = s.get(SectionMember, member_id)
        if m is None:
            raise ServiceError("Спортсмен не найден")
        if day < m.joined_at:
            raise ServiceError(
                f"Спортсмен принят в секцию {m.joined_at:%d.%m.%Y}"
            )
        if m.left_at and day > m.left_at:
            raise ServiceError(
                f"Спортсмен выбыл {m.left_at:%d.%m.%Y}"
            )

        existing = s.scalar(
            select(SectionAttendance).where(
                SectionAttendance.member_id == member_id,
                SectionAttendance.session_date == day,
                SectionAttendance.session_part == part,
            )
        )
        client = s.get(User, m.client_id)
        label = "утро" if part == "morning" else "вечер"

        if existing:
            log_action(
                s, actor_id, "delete", "section_attendance", existing.id,
                f"Снята отметка: {client.full_name}, {day:%d.%m.%Y} {label}",
            )
            s.delete(existing)
            s.commit()
            return False

        mark = SectionAttendance(
            member_id=member_id, session_date=day,
            session_part=part, marked_by=actor_id,
        )
        s.add(mark)
        s.flush()
        log_action(
            s, actor_id, "create", "section_attendance", mark.id,
            f"Посещение: {client.full_name}, {day:%d.%m.%Y} {label}",
        )
        s.commit()
        return True

# ---------- Результаты и разряды ----------

WEIGHT_CLASSES = {
    "male": ["55", "60", "65", "70", "75", "85", "95", "110", "110+"],
    "female": ["45", "49", "53", "57", "61", "69", "77", "86", "86+"],
}
RANK_ORDER = ["МСМК", "МС", "КМС", "I", "II", "III"]
GENDER_LABELS = {"male": "Мужской", "female": "Женский"}


@dataclass
class RecordRow:
    id: int
    record_date: date
    weight_class: str
    snatch: int
    clean_and_jerk: int
    total: int
    rank_code: str | None
    note: str | None
    created_by_name: str | None


def calc_rank(gender: str, weight_class: str, total: int) -> str | None:
    """Определяет разряд через хранимую функцию БД."""
    from sqlalchemy import text

    with SessionLocal() as s:
        return s.execute(
            text("SELECT calculate_rank(:g, :w, :t)"),
            {"g": gender, "w": weight_class, "t": total},
        ).scalar()


def list_records(member_id: int) -> list[RecordRow]:
    stmt = (
        select(SectionRecord)
        .where(SectionRecord.member_id == member_id)
        .order_by(
            SectionRecord.record_date.desc(), SectionRecord.id.desc()
        )
    )
    with SessionLocal() as s:
        result = []
        for r in s.scalars(stmt):
            author = s.get(User, r.created_by) if r.created_by else None
            result.append(RecordRow(
                id=r.id, record_date=r.record_date,
                weight_class=r.weight_class, snatch=r.snatch,
                clean_and_jerk=r.clean_and_jerk,
                total=r.snatch + r.clean_and_jerk,
                rank_code=r.rank_code, note=r.note,
                created_by_name=author.full_name if author else None,
            ))
        return result


def add_record(
    actor_id: int, member_id: int, record_date: date,
    weight_class: str, snatch: int, clean_and_jerk: int, note: str,
) -> None:
    if snatch <= 0 or clean_and_jerk <= 0:
        raise ServiceError("Укажите результаты в рывке и толчке")
    if record_date > date.today():
        raise ServiceError("Нельзя вносить результат будущей датой")

    with SessionLocal() as s:
        m = s.get(SectionMember, member_id)
        if m is None:
            raise ServiceError("Спортсмен не найден")
        if record_date < m.joined_at:
            raise ServiceError(
                f"Спортсмен принят в секцию {m.joined_at:%d.%m.%Y}"
            )
        if weight_class not in WEIGHT_CLASSES[m.gender]:
            raise ServiceError("Неверная весовая категория")

        total = snatch + clean_and_jerk
        rank = calc_rank(m.gender, weight_class, total)

        record = SectionRecord(
            member_id=member_id, record_date=record_date,
            weight_class=weight_class, snatch=snatch,
            clean_and_jerk=clean_and_jerk, rank_code=rank,
            note=note.strip() or None, created_by=actor_id,
        )
        s.add(record)
        s.flush()

        client = s.get(User, m.client_id)
        log_action(
            s, actor_id, "create", "section_records", record.id,
            f"Результат {client.full_name}: {weight_class} кг, "
            f"{snatch}+{clean_and_jerk}={total} кг"
            + (f", разряд {rank}" if rank else ", норматив не выполнен"),
        )
        s.commit()


def delete_record(actor_id: int, record_id: int) -> None:
    with SessionLocal() as s:
        r = s.get(SectionRecord, record_id)
        if r is None:
            raise ServiceError("Результат не найден")
        s.delete(r)
        log_action(
            s, actor_id, "delete", "section_records", record_id,
            "Удалён результат аттестации",
        )
        s.commit()