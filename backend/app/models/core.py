import uuid
from datetime import datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    SmallInteger,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Institution(Base):
    __tablename__ = "institutions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    email_domain: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    institution_id: Mapped[int | None] = mapped_column(ForeignKey("institutions.id"))
    email: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    username: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    role: Mapped[str] = mapped_column(Text, default="student", nullable=False)
    is_bot: Mapped[bool] = mapped_column(Boolean, default=False)
    banned: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    avatar: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")
    rank_points: Mapped[int] = mapped_column(Integer, default=0)
    reputation: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class UserSettings(Base):
    __tablename__ = "user_settings"

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), primary_key=True)
    invisible_default: Mapped[bool] = mapped_column(Boolean, default=False)
    hall_enabled: Mapped[bool | None] = mapped_column(Boolean)
    reduce_motion: Mapped[bool] = mapped_column(Boolean, default=False)
    anon_hall_mode: Mapped[str] = mapped_column(Text, default="hidden")
    consent_feed_issues: Mapped[bool] = mapped_column(Boolean, default=False)
    ai_provider: Mapped[str] = mapped_column(Text, default="none")
    ai_base_url: Mapped[str | None] = mapped_column(Text)
    ai_model: Mapped[str | None] = mapped_column(Text)


class Source(Base):
    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    kind: Mapped[str] = mapped_column(Text, nullable=False)  # issue|release|paper
    adapter: Mapped[str] = mapped_column(Text, nullable=False)
    name: Mapped[str | None] = mapped_column(Text)
    config: Mapped[dict | None] = mapped_column(JSONB)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    last_sync_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_status: Mapped[str | None] = mapped_column(Text)


class Issue(Base):
    __tablename__ = "issues"
    origin: Mapped[str] = mapped_column(Text, default="web", server_default="web")
    course: Mapped[str | None] = mapped_column(Text)
    difficulty: Mapped[int | None] = mapped_column(SmallInteger)
    est_weeks: Mapped[int | None] = mapped_column(Integer)
    est_budget_php: Mapped[int | None] = mapped_column(Integer)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    institution_id: Mapped[int | None] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    pain_point: Mapped[str | None] = mapped_column(Text)
    body: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, default="open")
    field: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    tags: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    sdg: Mapped[list[int] | None] = mapped_column(ARRAY(SmallInteger))
    domain: Mapped[str | None] = mapped_column(Text)  # hardware|software|both
    report_count: Mapped[int] = mapped_column(Integer, default=1)
    first_seen: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_seen: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    author_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    is_anonymous: Mapped[bool] = mapped_column(Boolean, default=False)
    visibility: Mapped[str] = mapped_column(Text, default="public")
    embedding: Mapped[list[float] | None] = mapped_column(Vector(384))
    content_hash: Mapped[str | None] = mapped_column(Text, unique=True)


class Release(Base):
    __tablename__ = "releases"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    source_id: Mapped[int | None] = mapped_column(ForeignKey("sources.id"))
    title: Mapped[str | None] = mapped_column(Text)
    changelog_summary: Mapped[str | None] = mapped_column(Text)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    tags: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    domain: Mapped[str | None] = mapped_column(Text)
    embedding: Mapped[list[float] | None] = mapped_column(Vector(384))
    content_hash: Mapped[str | None] = mapped_column(Text, unique=True)


class Paper(Base):
    __tablename__ = "papers"
    source_access_level: Mapped[str | None] = mapped_column(Text)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    institution_id: Mapped[int | None] = mapped_column(Integer)
    origin: Mapped[str] = mapped_column(Text, nullable=False)  # outside|campus
    source_id: Mapped[int | None] = mapped_column(ForeignKey("sources.id"))
    title: Mapped[str] = mapped_column(Text, nullable=False)
    authors: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    institution_name: Mapped[str | None] = mapped_column(Text)
    department: Mapped[str | None] = mapped_column(Text)
    year: Mapped[int | None] = mapped_column(Integer)
    abstract: Mapped[str | None] = mapped_column(Text)
    ai_summary: Mapped[str | None] = mapped_column(Text)
    keywords: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    url: Mapped[str] = mapped_column(Text, nullable=False)
    open_access: Mapped[bool | None] = mapped_column(Boolean)
    access_level: Mapped[str] = mapped_column(Text, default="public")
    embedding: Mapped[list[float] | None] = mapped_column(Vector(384))
    content_hash: Mapped[str | None] = mapped_column(Text, unique=True)


class Match(Base):
    __tablename__ = "matches"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    issue_id: Mapped[int] = mapped_column(ForeignKey("issues.id"))
    target_type: Mapped[str] = mapped_column(Text)  # release|paper
    target_id: Mapped[int] = mapped_column(BigInteger)
    score: Mapped[float] = mapped_column(Float)
    llm_verdict: Mapped[str | None] = mapped_column(Text)
    kind: Mapped[str] = mapped_column(Text, default="stable")  # stable|experimental
    advantages: Mapped[str | None] = mapped_column(Text)
    disadvantages: Mapped[str | None] = mapped_column(Text)
    verified_by: Mapped[str] = mapped_column(Text, default="score_only")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Proposal(Base):
    __tablename__ = "proposals"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    issue_id: Mapped[int | None] = mapped_column(BigInteger)
    user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    title: Mapped[str] = mapped_column(Text)
    summary: Mapped[str | None] = mapped_column(Text)
    domain: Mapped[str | None] = mapped_column(Text)
    difficulty: Mapped[int | None] = mapped_column(SmallInteger)
    est_weeks: Mapped[int | None] = mapped_column(Integer)
    team_size: Mapped[int | None] = mapped_column(Integer)
    budget_php: Mapped[int | None] = mapped_column(Integer)
    skills: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    plan: Mapped[dict | None] = mapped_column(JSONB)
    feasibility_score: Mapped[float | None] = mapped_column(Float)
    generated_by: Mapped[str] = mapped_column(Text, default="template")
    visibility: Mapped[str] = mapped_column(Text, default="private")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
