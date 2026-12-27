from datetime import datetime
from sqlalchemy import DateTime, ForeignKey, JSON, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.models.entities import Base, utc_now


class Owned:
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class Recommendation(Owned, Base):
    __tablename__ = "recommendations"
    input_snapshot: Mapped[dict] = mapped_column(JSON)
    model_version: Mapped[str] = mapped_column(String(120))
    result: Mapped[list] = mapped_column(JSON)


class Run(Owned, Base):
    __tablename__ = "ai_runs"
    feature: Mapped[str]
    provider_model: Mapped[str]
    prompt_version: Mapped[str]
    status: Mapped[str]
    duration_ms: Mapped[int]


class Project(Owned, Base):
    __tablename__ = "projects"
    title: Mapped[str] = mapped_column(String(160))
    domain: Mapped[str]
    sdg: Mapped[int]
    status: Mapped[str] = mapped_column(default="active")
    current_version: Mapped[int] = mapped_column(default=1)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class Revision(Base):
    __tablename__ = "project_revisions"
    __table_args__ = (UniqueConstraint("project_id", "version"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    version: Mapped[int]
    brief: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class Search(Base):
    __tablename__ = "research_searches"
    id: Mapped[int] = mapped_column(primary_key=True)
    project_revision_id: Mapped[int] = mapped_column(ForeignKey("project_revisions.id", ondelete="CASCADE"), index=True)
    query: Mapped[str]
    page: Mapped[int]
    sources: Mapped[dict] = mapped_column(JSON)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class Evidence(Base):
    __tablename__ = "research_results"
    __table_args__ = (UniqueConstraint("search_id", "source_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    search_id: Mapped[int] = mapped_column(ForeignKey("research_searches.id", ondelete="CASCADE"), index=True)
    source_type: Mapped[str]
    source_id: Mapped[str]
    title: Mapped[str]
    url: Mapped[str]
    excerpt: Mapped[str]
    details: Mapped[dict] = mapped_column(JSON)


class Analysis(Base):
    __tablename__ = "analyses"
    id: Mapped[int] = mapped_column(primary_key=True)
    search_id: Mapped[int] = mapped_column(ForeignKey("research_searches.id", ondelete="CASCADE"), index=True)
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("analyses.id", ondelete="CASCADE"), index=True)
    type: Mapped[str] = mapped_column(index=True)
    model_version: Mapped[str]
    score: Mapped[float | None]
    evidence_ids: Mapped[list] = mapped_column(JSON)
    result: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
