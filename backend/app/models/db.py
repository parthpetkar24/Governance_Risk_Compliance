from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import Boolean, DateTime, Integer, String, Text, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from app.config import get_db_path


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class CatalogueControlDB(Base):
    __tablename__ = "catalogue_controls"

    pk: Mapped[str] = mapped_column(String(64), primary_key=True)  # e.g. ISO27001:A.5.1
    standard: Mapped[str] = mapped_column(String(32), index=True)  # ISO27001 | ISO42001
    control_id: Mapped[str] = mapped_column(String(32), index=True)
    title: Mapped[str] = mapped_column(Text)
    statement: Mapped[str] = mapped_column(Text, default="")
    theme: Mapped[str] = mapped_column(String(128))
    source: Mapped[str] = mapped_column(String(32), default="seed")  # seed | pdf | manual
    sort_order: Mapped[int] = mapped_column(Integer, default=0)


class StandardUploadStatusDB(Base):
    __tablename__ = "standard_upload_status"

    standard: Mapped[str] = mapped_column(String(32), primary_key=True)
    status: Mapped[str] = mapped_column(String(32), default="seed")  # seed | parsed | warning | manual_fixed
    filename: Mapped[str] = mapped_column(String(256), default="")
    parsed_count: Mapped[int] = mapped_column(Integer, default=0)
    expected_count: Mapped[int] = mapped_column(Integer, default=0)
    theme_counts_json: Mapped[str] = mapped_column(Text, default="{}")
    warnings_json: Mapped[str] = mapped_column(Text, default="[]")
    include_control_text: Mapped[bool] = mapped_column(Boolean, default=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class OrganizationProfileDB(Base):
    __tablename__ = "organization_profile"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    name: Mapped[str] = mapped_column(String(256), default="")
    sectors_json: Mapped[str] = mapped_column(Text, default="[]")
    size_band: Mapped[str] = mapped_column(String(64), default="51-250")
    operating_countries_json: Mapped[str] = mapped_column(Text, default='["IN"]')
    data_subject_countries_json: Mapped[str] = mapped_column(Text, default='["IN"]')
    ai_roles_json: Mapped[str] = mapped_column(Text, default='["none"]')
    certification_target: Mapped[str] = mapped_column(String(32), default="both")  # 27001 | 42001 | both
    scope_statement: Mapped[str] = mapped_column(Text, default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class QuestionResponseDB(Base):
    __tablename__ = "question_responses"

    question_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    answer_json: Mapped[str] = mapped_column(Text, default="null")
    status: Mapped[str] = mapped_column(String(32), default="unanswered")  # answered | not_sure | not_applicable | unanswered
    note: Mapped[str] = mapped_column(Text, default="")
    evidence_ref: Mapped[str] = mapped_column(Text, default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class SoARowDB(Base):
    __tablename__ = "soa_rows"

    pk: Mapped[str] = mapped_column(String(64), primary_key=True)  # e.g. ISO27001:A.5.1
    standard: Mapped[str] = mapped_column(String(32), index=True)
    control_id: Mapped[str] = mapped_column(String(32), index=True)
    control_title: Mapped[str] = mapped_column(Text)
    theme: Mapped[str] = mapped_column(String(128))
    applicable: Mapped[bool] = mapped_column(Boolean, default=True)
    justification: Mapped[str] = mapped_column(Text, default="")
    implementation_status: Mapped[str] = mapped_column(String(64), default="Not implemented")
    basis_json: Mapped[str] = mapped_column(Text, default="[]")
    risk_driver: Mapped[str] = mapped_column(Text, default="Standard")
    control_owner: Mapped[str] = mapped_column(String(128), default="Unassigned")
    evidence_expected: Mapped[str] = mapped_column(Text, default="")
    regulatory_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    confidence: Mapped[str] = mapped_column(String(32), default="Low")
    review_flag: Mapped[bool] = mapped_column(Boolean, default=True)
    is_edited: Mapped[bool] = mapped_column(Boolean, default=False)
    edited_fields_json: Mapped[str] = mapped_column(Text, default="[]")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class ChangeLogDB(Base):
    __tablename__ = "change_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    entity_type: Mapped[str] = mapped_column(String(64))
    entity_id: Mapped[str] = mapped_column(String(64))
    field_name: Mapped[str] = mapped_column(String(64))
    old_value: Mapped[str] = mapped_column(Text, default="")
    new_value: Mapped[str] = mapped_column(Text, default="")
    actor: Mapped[str] = mapped_column(String(64), default="local-user")


_ENGINE_CACHE: dict[str, Any] = {}


def get_engine(db_path: Path | None = None):
    target = str((db_path or get_db_path()).resolve())
    if target not in _ENGINE_CACHE:
        engine = create_engine(
            f"sqlite:///{target}",
            connect_args={"check_same_thread": False},
            future=True,
        )
        Base.metadata.create_all(engine)
        _ENGINE_CACHE[target] = engine
    return _ENGINE_CACHE[target]


def get_session_factory(db_path: Path | None = None) -> sessionmaker[Session]:
    engine = get_engine(db_path)
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_db():
    SessionLocal = get_session_factory()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
