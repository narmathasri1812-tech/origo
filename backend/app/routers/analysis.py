from time import monotonic

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from app.core.config import get_settings
from app.models import StudentProfile
from app.models.discovery import Analysis, Evidence, Revision, Run, Search
from app.routers.discovery import DB, Student, Edit, current, save_revision, owned, timestamp
from app.services.innovation import assess, context, refine
from app.services.rate_limit import throttle
from app.services.similarity import compare

router = APIRouter(prefix="/projects/{project_id}")


class Target(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int = Field(ge=1)
    search_id: int = Field(ge=1)
    parent_id: int | None = None


class Choice(Target):
    alternative: int = Field(ge=0, le=2)


def latest(db, search_id, kind, parent_id=None):
    return db.scalar(select(Analysis).where(Analysis.search_id == search_id,
        Analysis.type == kind, Analysis.parent_id == parent_id).order_by(Analysis.id.desc()))


def state(db, project):
    revision = current(db, project)
    search = db.scalar(select(Search).where(Search.project_revision_id == revision.id)
                       .order_by(Search.id.desc()))
    reports = {}
    parent = None
    if search:
        for kind in ("similarity", "innovation", "ideas"):
            row = latest(db, search.id, kind, parent)
            if not row:
                break
            reports[kind] = row
            parent = row.id
    return revision, search, reports


def present(row):
    return dict(**row.result, id=row.id, search_id=row.search_id, model=row.model_version,
                created_at=timestamp(row.created_at), score=row.score)


@router.get("/analysis")
def reports(project_id: int, db: DB, user: Student):
    project = owned(db, user, project_id)
    revision, search, rows = state(db, project)
    previous = db.scalar(select(Analysis.id).join(Search, Search.id == Analysis.search_id)
                         .join(Revision, Revision.id == Search.project_revision_id)
                         .where(Revision.project_id == project_id).limit(1))
    return {"version": revision.version, "search_id": search.id if search else None,
            "outdated": previous is not None and not rows,
            **{key: present(value) for key, value in rows.items()}}


@router.get("/similarity")
def similarity_report(project_id: int, db: DB, user: Student):
    return reports(project_id, db, user).get("similarity")


@router.get("/innovation")
def innovation_report(project_id: int, db: DB, user: Student):
    return reports(project_id, db, user).get("innovation")


def checked(db, user, project_id, data, required):
    project = owned(db, user, project_id)
    revision, search, rows = state(db, project)
    if not search or revision.version != data.version or search.id != data.search_id:
        raise HTTPException(409, "Search the current revision and reload its evidence first.")
    if required and (required not in rows or rows[required].id != data.parent_id):
        raise HTTPException(409, "This report is outdated. Reload and repeat the preceding step.")
    return revision, search, rows


def calculate(project_id, data, db, user, kind):
    required = {"similarity": None, "innovation": "similarity", "ideas": "innovation"}[kind]
    revision, search, rows = checked(db, user, project_id, data, required)
    records = list(db.scalars(select(Evidence).where(Evidence.search_id == search.id)
                              .order_by(Evidence.id)))
    if not records:
        raise HTTPException(422, "There is no evidence to compare. Try another search.")
    throttle(("analysis", user.id), 15)
    config = get_settings()
    started = monotonic()
    model = "mock-analysis-v1" if config.mock_ai else config.generation_model
    if kind == "similarity":
        model = (config.llm_provider + "/" + config.embedding_model[:100]
                 if config.embedding_model and not config.mock_ai else "local-tfidf-v1")
    run = Run(user_id=user.id, feature=kind, provider_model=model,
              prompt_version="analysis-v1", status="failed")
    score = None
    try:
        if kind == "similarity":
            model, result = compare(revision.brief, records, config)
        else:
            profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
            constraints = {key: getattr(profile, key) for key in (
                "skills", "weekly_hours", "difficulty", "team_size", "budget", "deadline")} if profile else {}
            brief = {k: v for k, v in revision.brief.items() if k != "refinement"}
            payload = context(brief, constraints, rows["similarity"].result["ranked"], records)
            if kind == "innovation":
                result, score = assess(config, payload)
            else:
                result = refine(config, payload, rows["innovation"].result)
    except HTTPException:
        run.duration_ms = int(1000 * (monotonic() - started))
        db.add(run)
        db.commit()
        raise
    run.duration_ms = int(1000 * (monotonic() - started))
    run.status = "success"
    analysis = Analysis(search_id=search.id, parent_id=rows[required].id if required else None,
                        type=kind, model_version=model, result=result, score=score,
                        evidence_ids=[r.source_id for r in records])
    db.add_all([run, analysis])
    db.commit()
    return present(analysis)


@router.post("/similarity")
def similarity(project_id: int, data: Target, db: DB, user: Student):
    return calculate(project_id, data, db, user, "similarity")


@router.post("/innovation")
def innovation(project_id: int, data: Target, db: DB, user: Student):
    return calculate(project_id, data, db, user, "innovation")


@router.post("/ideas")
def ideas(project_id: int, data: Target, db: DB, user: Student):
    return calculate(project_id, data, db, user, "ideas")


@router.post("/revisions", status_code=201)
def adopt(project_id: int, data: Choice, db: DB, user: Student):
    revision, _, rows = checked(db, user, project_id, data, "ideas")
    options = rows["ideas"].result["alternatives"]
    if data.alternative >= len(options):
        raise HTTPException(422, "Select an available alternative.")
    option = options[data.alternative]
    brief = revision.brief.copy()
    brief.pop("refinement", None)
    if len(brief["features"]) >= 12:
        raise HTTPException(422, "The brief already has 12 features. Edit its scope first.")
    brief["features"] = [*brief["features"], option["feature"]]
    links = db.scalars(select(Evidence).where(Evidence.search_id == data.search_id,
                       Evidence.source_id.in_(option["evidence_ids"])))
    refinement = dict(**option, analysis_id=data.parent_id, model=rows["ideas"].model_version,
                      sources=[{"title": e.title, "url": e.url} for e in links])
    return save_revision(project_id, Edit(**brief, version=data.version), db, user, refinement)
