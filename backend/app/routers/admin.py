from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from app.core.config import get_settings
from app.core.security import current_user
from app.db.session import get_db
from app.models.entities import User, Session, utc_now

router = APIRouter(prefix="/admin", tags=["Administration"])

def allowed(user):
    return user.email.lower() in {
        email.strip().lower() for email in get_settings().admin_emails.split(",") if email.strip()
    }

@router.get("/access")
def access(user=Depends(current_user)):
    return {"allowed": allowed(user)}

@router.get("/users")
def users(page: int = Query(1, ge=1), db=Depends(get_db), user=Depends(current_user)):
    if not allowed(user):
        raise HTTPException(403, "Administrator access required.")
    total = db.scalar(select(func.count(User.id)))
    rows = db.scalars(select(User).order_by(User.id.desc()).offset((page-1)*25).limit(25)).all()
    ids = [row.id for row in rows]
    sessions = db.execute(select(Session.user_id, func.count(Session.id), func.max(Session.created_at),
                                 func.max(Session.expires_at)).where(
        Session.user_id.in_(ids), Session.expires_at > utc_now()).group_by(Session.user_id)).all()
    lookup = {row[0]: row[1:] for row in sessions}
    return {"total": total, "page": page, "page_size": 25, "users": [
        {"id": row.id, "full_name": row.full_name, "email": row.email,
         "created_at": row.created_at, "active_sessions": lookup.get(row.id, (0,None,None))[0],
         "signed_in_at": lookup.get(row.id, (0,None,None))[1],
         "expires_at": lookup.get(row.id, (0,None,None))[2]} for row in rows]}
