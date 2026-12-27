from datetime import date, datetime

from sqlalchemy import DateTime, ForeignKey, JSON, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.entities import Base, utc_now


class ProjectRow:
    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    revision: Mapped[int]
    model: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class Plan(ProjectRow, Base):
    __tablename__ = "plans"
    content: Mapped[dict] = mapped_column(JSON)


class Roadmap(ProjectRow, Base):
    __tablename__ = "roadmaps"
    __table_args__ = (UniqueConstraint("project_id", "version"),)
    plan_id: Mapped[int] = mapped_column(ForeignKey("plans.id", ondelete="CASCADE"))
    version: Mapped[int]


class Task(Base):
    __tablename__ = "tasks"
    id: Mapped[int] = mapped_column(primary_key=True)
    roadmap_id: Mapped[int] = mapped_column(ForeignKey("roadmaps.id", ondelete="CASCADE"), index=True)
    milestone: Mapped[str]
    title: Mapped[str]
    description: Mapped[str]
    status: Mapped[str] = mapped_column(default="todo")
    priority: Mapped[str]
    hours: Mapped[int]
    due_date: Mapped[date]
    criteria: Mapped[str]
    dependency_ids: Mapped[list] = mapped_column(JSON)
    notes: Mapped[str] = mapped_column(default="")
    blocker: Mapped[str] = mapped_column(default="")
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class Message(ProjectRow, Base):
    __tablename__ = "chat_messages"
    role: Mapped[str]
    content: Mapped[dict] = mapped_column(JSON)


class Document(ProjectRow, Base):
    __tablename__ = "documents"
    __table_args__ = (UniqueConstraint("project_id", "version"),)
    version: Mapped[int]
    title: Mapped[str]
    body: Mapped[str] = mapped_column(Text)
