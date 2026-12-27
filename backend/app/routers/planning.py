from datetime import date
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from app.models.discovery import Project
from app.models.entities import utc_now
from app.models.workspace import Plan, Roadmap, Task
from app.routers.discovery import DB, Student, current, owned, timestamp
from app.services.planning import (PlanDraft, Sequence, TaskInput, draft, schedule,
                                   sequence, validate)
from app.services.workspace import commit, context, generate, latest, progress, tasks
from app.services.rate_limit import throttle
from app.models import StudentProfile

router = APIRouter()


def plan_view(plan):
    if plan:
        return dict(**plan.content, id=plan.id, revision=plan.revision, model=plan.model,
                    created_at=timestamp(plan.created_at))


@router.get("/projects/{project_id}/plan")
def get_plan(project_id: int, db: DB, user: Student):
    return plan_view(latest(db, Plan, owned(db, user, project_id).id))


@router.post("/projects/{project_id}/plan")
def make_plan(project_id: int, db: DB, user: Student):
    project = owned(db, user, project_id)
    payload = context(db, project, current(db, project))
    model, result = generate(db, project, "plan", PlanDraft,
        "Plan a student MVP with separate enhancements. Explain technical choices and estimate person-hours "
        "using the team, time and budget constraints.", payload, lambda: draft(payload))
    plan = Plan(project_id=project.id, revision=project.current_version, model=model,
                content=result.model_dump())
    db.add(plan)
    commit(db)
    return plan_view(plan)


def task_values(task):
    return {key: getattr(task, key) for key in TaskInput.model_fields}


def roadmap_view(db, project):
    roadmap = latest(db, Roadmap, project.id)
    items = tasks(db, roadmap)
    plan = latest(db, Plan, project.id)
    profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == project.user_id))
    return dict(progress=progress(items), version=roadmap.version if roadmap else 0,
                deadline=profile.deadline if profile else None,
                revision=roadmap.revision if roadmap else None, model=roadmap.model if roadmap else None,
                outdated=bool(roadmap and (roadmap.revision != project.current_version or roadmap.plan_id != plan.id)),
                can_generate=bool(plan and plan.revision == project.current_version),
                tasks=[dict(**task_values(t), id=t.id, completed_at=timestamp(t.completed_at)
                            if t.completed_at else None) for t in items])


@router.get("/projects/{project_id}/roadmap")
def read_roadmap(project_id: int, db: DB, user: Student):
    return roadmap_view(db, owned(db, user, project_id))


@router.get("/upcoming")
def upcoming(db: DB, user: Student):
    results = []
    for project in db.scalars(select(Project).where(Project.user_id == user.id)):
        road = latest(db, Roadmap, project.id)
        if road:
            info = progress(tasks(db, road))
            if info["total"] > info["done"]:
                results.append(dict(**info, project_id=project.id, title=project.title))
    return sorted(results, key=lambda r: r["due"] or date.max)[:5]


@router.post("/projects/{project_id}/roadmap")
def make_roadmap(project_id: int, db: DB, user: Student):
    project = owned(db, user, project_id)
    payload = context(db, project, current(db, project))
    plan = latest(db, Plan, project.id)
    if not payload["plan"]:
        raise HTTPException(409, "Generate a plan for the current revision first.")
    old = latest(db, Roadmap, project.id)
    previous = tasks(db, old)
    constraints = payload["constraints"]
    capacity = (constraints.get("weekly_hours") or 6) * (constraints.get("team_size") or 1)
    if old and old.plan_id == plan.id:
        throttle(("workspace", user.id), 24)
        model, steps = old.model, []
    else:
        model, generated = generate(db, project, "roadmap", Sequence,
            "Generate ordered milestone tasks for the MVP. Include testable completion criteria, "
            "priorities and estimated person-hours. Each new task follows the preceding step.",
            payload, lambda: sequence(plan.content))
        steps = generated.steps
    roadmap = Roadmap(project_id=project.id, plan_id=plan.id, model=model,
                      revision=project.current_version, version=old.version + 1 if old else 1)
    db.add(roadmap)
    commit_rows(db, roadmap, previous, steps, capacity)
    return roadmap_view(db, project)


def commit_rows(db, roadmap, previous, steps, capacity):
    from sqlalchemy.exc import IntegrityError
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Another roadmap was saved. Reload before replanning.")
    elapsed = 0
    today = utc_now().date()
    mapping = {}
    rows = []
    for task in previous:
        values = task_values(task)
        if task.status != "done":
            elapsed += task.hours
            values["due_date"] = schedule(elapsed, capacity, today)
        clone = Task(roadmap_id=roadmap.id, **values, completed_at=task.completed_at)
        db.add(clone)
        db.flush()
        mapping[task.id] = clone.id
        rows.append(clone)
    for row in rows:
        row.dependency_ids = [mapping[i] for i in row.dependency_ids]
    # Replanning an unchanged plan only reschedules unfinished work.
    titles = {t.title.casefold() for t in previous}
    for step in steps:
        if step.title.casefold() in titles:
            continue
        titles.add(step.title.casefold())
        elapsed += step.hours
        row = Task(roadmap_id=roadmap.id, **step.model_dump(), due_date=schedule(elapsed, capacity, today),
                   dependency_ids=[rows[-1].id] if rows else [])
        db.add(row)
        db.flush()
        rows.append(row)
    if len(rows) > 60:
        raise HTTPException(422, "The roadmap exceeds the 60-task limit. Reduce scope.")
    validate(rows)
    commit(db)


class Patch(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str = Field(default="", min_length=1, max_length=120)
    milestone: str = Field(default="", min_length=1, max_length=120)
    description: str = Field(default="", min_length=1, max_length=1600)
    criteria: str = Field(default="", min_length=1, max_length=1600)
    priority: Literal["high", "medium", "low"] = "medium"
    status: Literal["todo", "doing", "blocked", "done"] = "todo"
    hours: int = Field(default=1, ge=1, le=500)
    due_date: date = Field(default_factory=date.today)
    dependency_ids: list[int] = Field(default_factory=list, max_length=60)
    notes: str = Field(default="", max_length=2000)
    blocker: str = Field(default="", max_length=500)


@router.patch("/tasks/{task_id}")
def update_task(task_id: int, data: Patch, db: DB, user: Student):
    task = db.scalar(select(Task).join(Roadmap).join(Project)
                     .where(Task.id == task_id, Project.user_id == user.id))
    if not task:
        raise HTTPException(404, "Task not found.")
    project = owned(db, user, db.get(Roadmap, task.roadmap_id).project_id)
    roadmap = latest(db, Roadmap, project.id)
    if roadmap.id != task.roadmap_id:
        raise HTTPException(409, "Reload the current roadmap before editing.")
    items = tasks(db, roadmap)
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(task, key, value)
    task.dependency_ids = list(dict.fromkeys(task.dependency_ids))
    validate(items)
    task.completed_at = (task.completed_at or utc_now()) if task.status == "done" else None
    commit(db)
    return roadmap_view(db, project)
