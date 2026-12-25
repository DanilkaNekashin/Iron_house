from __future__ import annotations

from datetime import date, datetime, time
from decimal import Decimal

from sqlalchemy import (
    Boolean, CheckConstraint, Date, DateTime, ForeignKey, Index, Integer,
    Numeric, String, Text, Time, UniqueConstraint, func, text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    login: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20))
    last_name: Mapped[str] = mapped_column(String(50))
    first_name: Mapped[str] = mapped_column(String(50))
    middle_name: Mapped[str | None] = mapped_column(String(50))
    phone: Mapped[str | None] = mapped_column(String(20))
    email: Mapped[str | None] = mapped_column(String(100))
    birth_date: Mapped[date | None] = mapped_column(Date)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )

    trainer_profile: Mapped["TrainerProfile | None"] = relationship(
        back_populates="user", uselist=False
    )
    memberships: Mapped[list["ClientMembership"]] = relationship(
        back_populates="client", foreign_keys="ClientMembership.client_id"
    )
    section_membership: Mapped["SectionMember | None"] = relationship(
        back_populates="client", foreign_keys="SectionMember.client_id",
        uselist=False,
    )

    __table_args__ = (
        CheckConstraint(
            "role IN ('client', 'trainer', 'admin')",
            name="role_valid",
        ),
    )

    @property
    def full_name(self) -> str:
        parts = [self.last_name, self.first_name, self.middle_name]
        return " ".join(p for p in parts if p)


class TrainerProfile(Base):
    __tablename__ = "trainer_profiles"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True
    )
    specialization: Mapped[str | None] = mapped_column(String(100))
    experience_years: Mapped[int | None] = mapped_column(Integer)
    description: Mapped[str | None] = mapped_column(Text)
    is_head: Mapped[bool] = mapped_column(Boolean, default=False)
    payment_type: Mapped[str] = mapped_column(String(20), default="per_session")
    personal_price: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    club_share: Mapped[int] = mapped_column(Integer, default=40)
    salary: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    hired_at: Mapped[date | None] = mapped_column(Date)

    user: Mapped["User"] = relationship(back_populates="trainer_profile")

    __table_args__ = (
        CheckConstraint(
            "payment_type IN ('per_session', 'salary')",
            name="payment_type_valid",
        ),
        CheckConstraint(
            "(payment_type = 'per_session' AND personal_price IS NOT NULL "
            "AND salary IS NULL) OR "
            "(payment_type = 'salary' AND salary IS NOT NULL "
            "AND personal_price IS NULL)",
            name="payment_fields_match_type",
        ),
        CheckConstraint(
            "club_share BETWEEN 0 AND 100", name="club_share_valid"
        ),
        Index(
            "uq_single_head_trainer",
            "is_head",
            unique=True,
            postgresql_where=text("is_head = true"),
        ),
    )


class SectionMember(Base):
    __tablename__ = "section_members"

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True)
    gender: Mapped[str] = mapped_column(String(10), default="male")
    joined_at: Mapped[date] = mapped_column(Date)
    left_at: Mapped[date | None] = mapped_column(Date)
    added_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    note: Mapped[str | None] = mapped_column(Text)

    client: Mapped["User"] = relationship(
        back_populates="section_membership", foreign_keys=[client_id]
    )

    __table_args__ = (
        CheckConstraint(
            "left_at IS NULL OR left_at >= joined_at",
            name="left_after_joined",
        ),
        CheckConstraint(
            "gender IN ('male', 'female')", name="gender_valid"
        ),
    )


class Hall(Base):
    __tablename__ = "halls"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True)
    capacity: Mapped[int | None] = mapped_column(Integer)
    is_group: Mapped[bool] = mapped_column(Boolean, default=False)


class GroupType(Base):
    __tablename__ = "group_types"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True)
    duration_minutes: Mapped[int] = mapped_column(Integer)
    description: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        CheckConstraint("duration_minutes > 0", name="duration_positive"),
    )


class MembershipType(Base):
    __tablename__ = "membership_types"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    kind: Mapped[str] = mapped_column(String(20))
    duration_days: Mapped[int | None] = mapped_column(Integer)
    visits_total: Mapped[int | None] = mapped_column(Integer)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    __table_args__ = (
        CheckConstraint(
            "kind IN ('unlimited', 'visits')", name="kind_valid"
        ),
        CheckConstraint(
            "(kind = 'unlimited' AND duration_days IS NOT NULL "
            "AND visits_total IS NULL) OR "
            "(kind = 'visits' AND duration_days IS NULL "
            "AND visits_total IS NOT NULL)",
            name="fields_match_kind",
        ),
        CheckConstraint("price >= 0", name="price_non_negative"),
    )


class ClientMembership(Base):
    __tablename__ = "client_memberships"

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    membership_type_id: Mapped[int] = mapped_column(
        ForeignKey("membership_types.id")
    )
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
    visits_left: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(20), default="active")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )

    client: Mapped["User"] = relationship(
        back_populates="memberships", foreign_keys=[client_id]
    )
    membership_type: Mapped["MembershipType"] = relationship()
    visits: Mapped[list["Visit"]] = relationship(
        back_populates="client_membership"
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('active', 'expired', 'used_up', 'closed')",
            name="status_valid",
        ),
        CheckConstraint(
            "visits_left IS NULL OR visits_left >= 0",
            name="visits_left_non_negative",
        ),
    )


class Visit(Base):
    __tablename__ = "visits"

    id: Mapped[int] = mapped_column(primary_key=True)
    client_membership_id: Mapped[int] = mapped_column(
        ForeignKey("client_memberships.id"), index=True
    )
    visit_datetime: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )
    registered_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))

    client_membership: Mapped["ClientMembership"] = relationship(
        back_populates="visits"
    )


class GroupSession(Base):
    __tablename__ = "group_sessions"

    id: Mapped[int] = mapped_column(primary_key=True)
    group_type_id: Mapped[int] = mapped_column(ForeignKey("group_types.id"))
    trainer_id: Mapped[int] = mapped_column(
        ForeignKey("trainer_profiles.id")
    )
    hall_id: Mapped[int] = mapped_column(ForeignKey("halls.id"))
    start_time: Mapped[datetime] = mapped_column(DateTime, index=True)
    end_time: Mapped[datetime] = mapped_column(DateTime)
    capacity: Mapped[int] = mapped_column(Integer)
    kind: Mapped[str] = mapped_column(String(20), default="extra")
    status: Mapped[str] = mapped_column(String(20), default="planned")

    group_type: Mapped["GroupType"] = relationship()
    trainer: Mapped["TrainerProfile"] = relationship()
    hall: Mapped["Hall"] = relationship()
    enrollments: Mapped[list["GroupEnrollment"]] = relationship(
        back_populates="group_session"
    )

    __table_args__ = (
        CheckConstraint("end_time > start_time", name="time_order"),
        CheckConstraint("capacity > 0", name="capacity_positive"),
        CheckConstraint(
            "status IN ('planned', 'done', 'cancelled')",
            name="status_valid",
        ),
        CheckConstraint(
            "kind IN ('regular', 'extra')", name="kind_valid"
        ),
    )


class GroupEnrollment(Base):
    __tablename__ = "group_enrollments"

    id: Mapped[int] = mapped_column(primary_key=True)
    group_session_id: Mapped[int] = mapped_column(
        ForeignKey("group_sessions.id", ondelete="CASCADE")
    )
    client_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    enrolled_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )
    status: Mapped[str] = mapped_column(String(20), default="enrolled")

    group_session: Mapped["GroupSession"] = relationship(
        back_populates="enrollments"
    )
    client: Mapped["User"] = relationship()

    __table_args__ = (
        UniqueConstraint(
            "group_session_id", "client_id", name="uq_session_client"
        ),
        CheckConstraint(
            "status IN ('enrolled', 'attended', 'no_show', 'cancelled')",
            name="status_valid",
        ),
    )


class TrainerSlot(Base):
    __tablename__ = "trainer_slots"

    id: Mapped[int] = mapped_column(primary_key=True)
    trainer_id: Mapped[int] = mapped_column(
        ForeignKey("trainer_profiles.id"), index=True
    )
    start_time: Mapped[datetime] = mapped_column(DateTime, index=True)
    end_time: Mapped[datetime] = mapped_column(DateTime)
    capacity: Mapped[int] = mapped_column(Integer, default=2)
    is_booked: Mapped[bool] = mapped_column(Boolean, default=False)

    trainer: Mapped["TrainerProfile"] = relationship()

    __table_args__ = (
        CheckConstraint("end_time > start_time", name="time_order"),
        CheckConstraint("capacity > 0", name="capacity_positive"),
    )


class PersonalTraining(Base):
    __tablename__ = "personal_trainings"

    id: Mapped[int] = mapped_column(primary_key=True)
    slot_id: Mapped[int] = mapped_column(
        ForeignKey("trainer_slots.id"), index=True
    )
    client_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    trainer_id: Mapped[int] = mapped_column(
        ForeignKey("trainer_profiles.id")
    )
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    club_share: Mapped[int] = mapped_column(Integer, default=40)
    status: Mapped[str] = mapped_column(String(20), default="booked")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )

    slot: Mapped["TrainerSlot"] = relationship()
    client: Mapped["User"] = relationship()
    trainer: Mapped["TrainerProfile"] = relationship()

    __table_args__ = (
        UniqueConstraint("slot_id", "client_id", name="uq_slot_client"),
        CheckConstraint("price >= 0", name="price_non_negative"),
        CheckConstraint(
            "club_share BETWEEN 0 AND 100", name="club_share_valid"
        ),
        CheckConstraint(
            "status IN ('booked', 'done', 'no_show', 'cancelled')",
            name="status_valid",
        ),
    )


class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    method: Mapped[str] = mapped_column(String(20))
    payment_date: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), index=True
    )
    client_membership_id: Mapped[int | None] = mapped_column(
        ForeignKey("client_memberships.id")
    )
    personal_training_id: Mapped[int | None] = mapped_column(
        ForeignKey("personal_trainings.id")
    )
    accepted_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))

    __table_args__ = (
        CheckConstraint("amount > 0", name="amount_positive"),
        CheckConstraint(
            "method IN ('cash', 'card', 'transfer')", name="method_valid"
        ),
        CheckConstraint(
            "(client_membership_id IS NOT NULL "
            "AND personal_training_id IS NULL) OR "
            "(client_membership_id IS NULL "
            "AND personal_training_id IS NOT NULL)",
            name="exactly_one_target",
        ),
    )


class AuditLog(Base):
    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(String(50))
    table_name: Mapped[str | None] = mapped_column(String(50))
    record_id: Mapped[int | None] = mapped_column(Integer)
    details: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), index=True
    )

    user: Mapped["User"] = relationship()


class ScheduleTemplateItem(Base):
    """Ячейка шаблона недельного расписания."""

    __tablename__ = "schedule_template_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    weekday: Mapped[int] = mapped_column(Integer)
    start_time: Mapped[time] = mapped_column(Time)
    group_type_id: Mapped[int] = mapped_column(ForeignKey("group_types.id"))
    trainer_id: Mapped[int] = mapped_column(
        ForeignKey("trainer_profiles.id")
    )
    hall_id: Mapped[int] = mapped_column(ForeignKey("halls.id"))
    capacity: Mapped[int] = mapped_column(Integer)

    group_type: Mapped["GroupType"] = relationship()
    trainer: Mapped["TrainerProfile"] = relationship()
    hall: Mapped["Hall"] = relationship()

    __table_args__ = (
        UniqueConstraint("weekday", "start_time", name="uq_weekday_time"),
        CheckConstraint("weekday BETWEEN 0 AND 6", name="weekday_valid"),
        CheckConstraint("capacity > 0", name="capacity_positive"),
    )

class SectionAttendance(Base):
    """Отметка о посещении тренировки секции."""

    __tablename__ = "section_attendance"

    id: Mapped[int] = mapped_column(primary_key=True)
    member_id: Mapped[int] = mapped_column(
        ForeignKey("section_members.id", ondelete="CASCADE"), index=True
    )
    session_date: Mapped[date] = mapped_column(Date, index=True)
    session_part: Mapped[str] = mapped_column(String(10))
    marked_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    marked_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )

    member: Mapped["SectionMember"] = relationship()

    __table_args__ = (
        UniqueConstraint(
            "member_id", "session_date", "session_part",
            name="uq_member_date_part",
        ),
        CheckConstraint(
            "session_part IN ('morning', 'evening')",
            name="session_part_valid",
        ),
    )
class RankStandard(Base):
    """Разрядный норматив: сумма двоеборья для разряда."""

    __tablename__ = "rank_standards"

    id: Mapped[int] = mapped_column(primary_key=True)
    gender: Mapped[str] = mapped_column(String(10))
    weight_class: Mapped[str] = mapped_column(String(10))
    rank_code: Mapped[str] = mapped_column(String(10))
    total_kg: Mapped[int] = mapped_column(Integer)
    sort_order: Mapped[int] = mapped_column(Integer)

    __table_args__ = (
        UniqueConstraint(
            "gender", "weight_class", "rank_code",
            name="uq_gender_class_rank",
        ),
        CheckConstraint(
            "gender IN ('male', 'female')", name="gender_valid"
        ),
        CheckConstraint("total_kg > 0", name="total_positive"),
    )


class SectionRecord(Base):
    """Результат аттестации спортсмена секции."""

    __tablename__ = "section_records"

    id: Mapped[int] = mapped_column(primary_key=True)
    member_id: Mapped[int] = mapped_column(
        ForeignKey("section_members.id", ondelete="CASCADE"), index=True
    )
    record_date: Mapped[date] = mapped_column(Date, index=True)
    weight_class: Mapped[str] = mapped_column(String(10))
    snatch: Mapped[int] = mapped_column(Integer)
    clean_and_jerk: Mapped[int] = mapped_column(Integer)
    rank_code: Mapped[str | None] = mapped_column(String(10))
    note: Mapped[str | None] = mapped_column(Text)
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )

    member: Mapped["SectionMember"] = relationship()

    __table_args__ = (
        CheckConstraint("snatch > 0", name="snatch_positive"),
        CheckConstraint("clean_and_jerk > 0", name="jerk_positive"),
    )
