from typing import Literal

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from app.models.discovery import Evidence, Project, Search
from app.models.workspace import Document, Message, Roadmap
from app.routers.discovery import DB, Student, current, owned, timestamp
from app.services.assistance import Question, Reply, Sections, document, markdown, pdf, respond
from app.services.workspace import commit, context, generate, latest, progress, tasks

router = APIRouter()


def messages(db, project_id):
    rows = db.scalars(select(Message).where(Message.project_id == project_id)
                      .order_by(Message.id.desc()).limit(100))
    return [dict(id=m.id, revision=m.revision, role=m.role, content=m.content,
                 created_at=timestamp(m.created_at), model=m.model) for m in rows][::-1]


@router.get("/projects/{project_id}/assistant")
def chat(project_id: int, db: DB, user: Student):
    return messages(db, owned(db, user, project_id).id)


@router.post("/projects/{project_id}/assistant")
def ask(project_id: int, question: Question, db: DB, user: Student):
    project = owned(db, user, project_id)
    payload = context(db, project, current(db, project))
    info = progress(tasks(db, latest(db, Roadmap, project.id)))
    info.pop("due")
    history = [m for m in messages(db, project.id) if m["revision"] == project.current_version]
    payload.update(request=question.model_dump(), progress=info,
                   history=[dict(role=m["role"], text=m["content"].get("question") or
                                 m["content"].get("answer")) for m in history[-6:]])
    model, reply = generate(db, project, "assistant", Reply,
        "Answer the student's request about this project. For debugging diagnose the likely cause, explain "
        "it, suggest a patch in code and provide testing instructions. Never claim to run code.",
        payload, lambda: respond(payload))
    for role, content in [("user", {"question": question.question, "mode": question.mode}),
                          ("assistant", reply.model_dump())]:
        db.add(Message(project_id=project.id, revision=project.current_version,
                       role=role, content=content, model=model))
    commit(db)
    return messages(db, project.id)


def view(row):
    return dict(id=row.id, title=row.title, version=row.version, body=row.body,
                model=row.model, revision=row.revision, created_at=timestamp(row.created_at))


def accessible(db, user, document_id):
    row = db.scalar(select(Document).join(Project).where(
        Project.user_id == user.id, Document.id == document_id))
    if not row:
        raise HTTPException(404, "Document not found.")
    return row


@router.get("/projects/{project_id}/documents")
def drafts(project_id: int, db: DB, user: Student):
    project = owned(db, user, project_id)
    return [view(row) for row in db.scalars(select(Document).where(Document.project_id == project.id)
                                           .order_by(Document.version.desc()))]


@router.post("/projects/{project_id}/documents", status_code=201)
def create_document(project_id: int, db: DB, user: Student):
    project = owned(db, user, project_id)
    revision = current(db, project)
    payload = context(db, project, revision)
    previous = latest(db, Document, project_id)
    model, sections = generate(db, project, "documents", Sections,
        "Draft proposed academic project documentation. Use future tense for planned work. "
        "Do not include references, URLs, screenshots or results.", payload, lambda: document(payload))
    search = db.scalar(select(Search).where(Search.project_revision_id == revision.id)
                       .order_by(Search.id.desc()))
    refs = list(db.scalars(select(Evidence).where(Evidence.search_id == search.id))) if search else []
    body = markdown(project.title, sections, refs, model)
    row = Document(project_id=project.id, revision=revision.version, title=project.title,
                   body=body, version=previous.version + 1 if previous else 1, model=model)
    db.add(row)
    commit(db)
    return view(row)


class Changes(BaseModel):
    model_config = ConfigDict(extra="forbid")
    body: str = Field(min_length=1, max_length=30000)
    latest_version: int = Field(ge=1)


@router.patch("/documents/{document_id}")
def update_document(document_id: int, data: Changes, db: DB, user: Student):
    source = accessible(db, user, document_id)
    if not data.body.strip():
        raise HTTPException(422, "Enter some document text.")
    previous = latest(db, Document, source.project_id)
    if data.latest_version != previous.version:
        raise HTTPException(409, "A newer version exists. Copy your edits before reloading.")
    row = Document(project_id=source.project_id, title=source.title, revision=source.revision,
                   model=source.model, body=data.body, version=previous.version + 1)
    db.add(row)
    commit(db)
    return view(row)


@router.get("/documents/{document_id}/export")
def export(document_id: int, db: DB, user: Student, format: Literal["md", "pdf"] = "md"):
    row = accessible(db, user, document_id)
    content = pdf(row.body) if format == "pdf" else row.body.encode("utf-8")
    return Response(content, media_type="application/pdf" if format == "pdf" else "text/markdown",
                    headers={"Content-Disposition": f'attachment; filename="project-{row.project_id}-v{row.version}.{format}"',
                             "X-Content-Type-Options": "nosniff"})
