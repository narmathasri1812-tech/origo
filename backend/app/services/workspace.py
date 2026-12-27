from time import monotonic

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.config import get_settings
from app.models import StudentProfile
from app.models.discovery import Run
from app.models.workspace import Plan, Roadmap, Task
from app.services.provider import structured
from app.services.rate_limit import throttle


def latest(db, table, project_id):
    return db.scalar(select(table).where(table.project_id == project_id).order_by(table.id.desc()))


def commit(db):
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Another change was saved. Reload to review it.")


def context(db, project, revision):
    profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == project.user_id))
    plan = latest(db, Plan, project.id)
    brief = {k: v for k, v in revision.brief.items() if k != "refinement"}
    return {"brief": brief, "constraints": {k: getattr(profile, k) for k in (
        "skills", "difficulty", "weekly_hours", "deadline", "team_size", "budget")} if profile else {},
        "plan": plan.content if plan and plan.revision == revision.version else None}


def generate(db, project, feature, schema, task, payload, local):
    throttle(("workspace", project.user_id), 24)
    settings = get_settings()
    model = "mock-workspace-v1" if settings.mock_ai else settings.generation_model
    run = Run(user_id=project.user_id, feature=feature, provider_model=model,
              prompt_version="workspace-v1", status="failed")
    start = monotonic()
    try:
        if settings.mock_ai:
            result = schema.model_validate(local())
        else:
            result = structured(settings, task, schema, payload)
    except HTTPException:
        run.duration_ms = int((monotonic() - start) * 1000)
        db.add(run)
        db.commit()
        raise
    run.duration_ms = int((monotonic() - start) * 1000)
    run.status = "success"
    db.add(run)
    return model, result


def tasks(db, roadmap):
    if not roadmap:
        return []
    return list(db.scalars(select(Task).where(Task.roadmap_id == roadmap.id).order_by(Task.id)))


def progress(rows):
    done = sum(t.status == "done" for t in rows)
    finished = {t.id for t in rows if t.status == "done"}
    available = [t for t in rows if t.status not in ("done", "blocked")
                 and set(t.dependency_ids) <= finished]
    next_task = min(available, key=lambda t: (t.due_date, ["high", "medium", "low"].index(t.priority)),
                    default=None)
    action = ("No tasks yet" if not rows else "All tasks complete" if done == len(rows)
              else next_task.title if next_task else "Review blocked tasks")
    return {"done": done, "total": len(rows), "percent": round(100 * done / len(rows), 1) if rows else 0,
            "next": action, "due": next_task.due_date if next_task else None}
