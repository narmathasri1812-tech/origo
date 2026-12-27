from datetime import timedelta, timezone
from time import monotonic
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import current_user
from app.db.session import get_db
from app.integrations.research import search
from app.models import User, StudentProfile
from app.models.discovery import Project, Recommendation, Revision, Run, Search, Evidence
from app.models.entities import utc_now
from app.services.ideas import Brief, Label, generate, rank
from app.services.rate_limit import throttle

router = APIRouter()
DB = Annotated[Session, Depends(get_db)]
Student = Annotated[User, Depends(current_user)]


def timestamp(value):
    # SQLite returns naive UTC. PostgreSQL may return aware local time.
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


@router.get("/discovery/settings")
def settings(user: Student):
    config = get_settings()
    return {"mock": config.mock_ai, "provider": config.llm_provider, "model": config.llm_model,
            "embedding_model": config.embedding_model if not config.mock_ai else "",
            "remote_embeddings": bool(config.embedding_model and not config.mock_ai and config.llm_provider == "gemini")}


def present(row):
    return {"id": row.id, "model": row.model_version, "created_at": timestamp(row.created_at),
            "ideas": row.result, "preferences": {k: row.input_snapshot.get(k)
            for k in ("sdgs", "budget", "difficulty", "team_size")}}


@router.get("/recommendations")
def history(db: DB, user: Student):
    rows = db.scalars(select(Recommendation).where(Recommendation.user_id == user.id)
                      .order_by(Recommendation.id.desc()).limit(10))
    return [present(row) for row in rows]


@router.post("/recommendations")
def recommend(db: DB, user: Student):
    profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    if not profile or not (profile.interests or profile.domains):
        raise HTTPException(422, "Add an interest or preferred domain to your profile first.")
    throttle(("ideas", user.id), 6)
    snapshot = {key: getattr(profile, key) for key in (
        "skills", "interests", "domains", "career_goal", "sdgs", "difficulty",
        "weekly_hours", "budget", "team_size", "deadline")}
    config = get_settings()
    model = "mock-v1" if config.mock_ai else config.generation_model
    start = monotonic()
    run = Run(user_id=user.id, feature="recommendations", provider_model=model,
              prompt_version=config.prompt_version, status="failed")
    try:
        suggestions = generate(snapshot, config)
    except HTTPException:
        run.duration_ms = int(1000 * (monotonic() - start))
        db.add(run)
        db.commit()
        raise
    run.status = "success"
    run.duration_ms = int(1000 * (monotonic() - start))
    results = [rank(item, snapshot) for item in suggestions.ideas]
    results.sort(key=lambda item: item["score"], reverse=True)
    row = Recommendation(user_id=user.id, model_version=model, input_snapshot=snapshot, result=results)
    db.add_all([run, row])
    db.commit()
    return present(row)


def owned(db, user, project_id):
    project = db.scalar(select(Project).where(Project.id == project_id, Project.user_id == user.id))
    if not project:
        raise HTTPException(404, "Project not found.")
    return project


def current(db, project):
    return db.scalar(select(Revision).where(Revision.project_id == project.id,
                                           Revision.version == project.current_version))


def details(db, project):
    rev = current(db, project)
    return dict(**rev.brief, id=project.id, version=rev.version,
                updated_at=timestamp(project.updated_at))


@router.get("/projects")
def projects(db: DB, user: Student):
    rows = db.scalars(select(Project).where(Project.user_id == user.id)
                      .order_by(Project.updated_at.desc()))
    return [dict(id=p.id, title=p.title, domain=p.domain, sdg=p.sdg,
                 version=p.current_version, updated_at=timestamp(p.updated_at)) for p in rows]


@router.post("/projects", status_code=201)
def create(data: Brief, db: DB, user: Student):
    project = Project(user_id=user.id, title=data.title, domain=data.domain, sdg=data.sdg)
    db.add(project)
    db.flush()
    db.add(Revision(project_id=project.id, version=1, brief=data.model_dump()))
    db.commit()
    return details(db, project)


@router.get("/projects/{project_id}")
def read(project_id: int, db: DB, user: Student):
    return details(db, owned(db, user, project_id))


class Edit(Brief):
    version: int = Field(ge=1)


@router.patch("/projects/{project_id}")
def edit(project_id: int, data: Edit, db: DB, user: Student):
    return save_revision(project_id, data, db, user)


def save_revision(project_id, data, db, user, refinement=None):
    project = owned(db, user, project_id)
    conflict = HTTPException(409, "The project changed. Reload before editing.")
    if project.current_version != data.version:
        raise conflict
    brief = data.model_dump(exclude={"version"})
    previous = current(db, project).brief
    if refinement:
        brief["refinement"] = refinement
    elif previous.get("refinement", {}).get("feature") in brief["features"]:
        brief["refinement"] = previous["refinement"]
    if brief != previous:
        project.title, project.domain, project.sdg = data.title, data.domain, data.sdg
        project.current_version += 1
        db.add(Revision(project_id=project.id, version=project.current_version, brief=brief))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            raise conflict
    return details(db, project)


@router.delete("/projects/{project_id}", status_code=204)
def remove(project_id: int, db: DB, user: Student):
    db.delete(owned(db, user, project_id))
    db.commit()


class Query(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: Label
    version: int = Field(ge=1)
    page: int = Field(default=1, ge=1, le=10)
    refresh: bool = False


def report(db, row, cached=False):
    if not row:
        return None
    rows = db.scalars(select(Evidence).where(Evidence.search_id == row.id).order_by(Evidence.id))
    return dict(search_id=row.id, query=row.query, page=row.page, sources=row.sources, cached=cached,
                retrieved_at=timestamp(row.retrieved_at),
                results=[dict(source_type=r.source_type, source_id=r.source_id, title=r.title,
                              url=r.url, excerpt=r.excerpt, details=r.details) for r in rows])


@router.get("/projects/{project_id}/research")
def research(project_id: int, db: DB, user: Student):
    project = owned(db, user, project_id)
    rows = db.execute(select(Search, Revision.version).join(Revision)
                      .where(Revision.project_id == project.id).order_by(Search.id.desc())).first()
    if not rows:
        return None
    return dict(**report(db, rows[0], True), version=rows[1])


@router.post("/projects/{project_id}/research")
def lookup(project_id: int, data: Query, db: DB, user: Student):
    project = owned(db, user, project_id)
    if project.current_version != data.version:
        raise HTTPException(409, "Reload to search the current revision.")
    rev = current(db, project)
    if not data.refresh:
        hit = db.scalar(select(Search).where(Search.project_revision_id == rev.id,
            Search.retrieved_at >= utc_now() - timedelta(minutes=15)).order_by(Search.id.desc()))
        if (hit and hit.query == data.query and hit.page == data.page
                and all(s in ("live", "no results") for s in hit.sources.values())):
            return dict(**report(db, hit, True), version=rev.version)
    throttle(("research", user.id), 8)
    statuses, results = search(data.query, data.page, get_settings().github_token)
    row = Search(project_revision_id=rev.id, query=data.query, page=data.page, sources=statuses)
    db.add(row)
    db.flush()
    db.add_all([Evidence(search_id=row.id, **result) for result in results])
    db.commit()
    return dict(**report(db, row), version=rev.version)
