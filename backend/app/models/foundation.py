from datetime import date, datetime

from sqlalchemy import (
    CHAR,
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import INET, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.time_utils import utc_now


class IdSequence(Base):
    __tablename__ = "id_sequences"

    prefix: Mapped[str] = mapped_column(CHAR(3), primary_key=True)
    year: Mapped[int] = mapped_column(Integer, primary_key=True)
    last_val: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)


class DomainWhitelist(Base):
    __tablename__ = "domain_whitelist"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    domain: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    is_external_vendor_override: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    updated_by_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    created_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class User(Base):
    """ZERO password / password_hash column."""
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("display_id ~ '^USR-[0-9]{4}-[0-9]{9}$'", name="ck_users_did"),
        CheckConstraint(
            "role IN ('HIA_CAE','Audit_Manager','Auditor','ACB_Board_ReadOnly','Sys_Admin')",
            name="ck_users_role",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    display_id: Mapped[str] = mapped_column(CHAR(18), nullable=False, unique=True, index=True)
    email: Mapped[str] = mapped_column(String(320), nullable=False, unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    role: Mapped[str] = mapped_column(String(40), nullable=False)
    department: Mapped[str] = mapped_column(String(120), nullable=False)
    is_audit_function: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    audit_tenure_start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class OtpChallenge(Base):
    __tablename__ = "otp_challenges"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(320), nullable=False, index=True)
    purpose: Mapped[str] = mapped_column(String(30), nullable=False)
    magic_link_token_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    otp_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    expires_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    consumed_at_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    request_ip: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class MagicLink(Base):
    __tablename__ = "magic_links"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    auditee_email: Mapped[str] = mapped_column(String(320), nullable=False)
    target_module: Mapped[str] = mapped_column(CHAR(3), nullable=False)
    target_record_id: Mapped[str] = mapped_column(CHAR(18), nullable=False)
    allowed_actions: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_revoked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    issued_by_email: Mapped[str] = mapped_column(String(320), nullable=False)
    created_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class AuthSession(Base):
    __tablename__ = "auth_sessions"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    session_tier: Mapped[str] = mapped_column(String(20), nullable=False)
    user_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("users.id"), nullable=True)
    actor_email: Mapped[str] = mapped_column(String(320), nullable=False)
    actor_role: Mapped[str] = mapped_column(String(40), nullable=False)
    is_audit_function: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    scoped_target_module: Mapped[str | None] = mapped_column(CHAR(3), nullable=True)
    scoped_target_record_id: Mapped[str | None] = mapped_column(CHAR(18), nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_activity_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    expires_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_revoked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    __table_args__ = ({"postgresql_partition_by": "RANGE (timestamp_utc)"},)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    timestamp_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True, nullable=False, default=utc_now)
    display_id: Mapped[str] = mapped_column(CHAR(18), nullable=False, index=True)
    actor_email: Mapped[str] = mapped_column(String(320), nullable=False)
    actor_role: Mapped[str] = mapped_column(String(40), nullable=False)
    audit_id_context: Mapped[str | None] = mapped_column(CHAR(18), nullable=True)
    module_name: Mapped[str] = mapped_column(String(40), nullable=False)
    record_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    action_type: Mapped[str] = mapped_column(String(30), nullable=False)
    old_value_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    new_value_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    ip_address: Mapped[str | None] = mapped_column(INET, nullable=True)
    user_agent: Mapped[str | None] = mapped_column(Text, nullable=True)
    prev_row_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    row_hash_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
