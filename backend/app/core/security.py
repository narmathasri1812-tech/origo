import hashlib
import secrets
from datetime import timedelta
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, InvalidHashError
from fastapi import Depends, HTTPException, Request, Response
from sqlalchemy import select, delete
from sqlalchemy.orm import Session as DBSession
from app.core.config import get_settings
from app.db.session import get_db
from app.models.entities import Session, User, utc_now

COOKIE = "projectpath_session"
hasher = PasswordHasher()
DUMMY_HASH = hasher.hash(secrets.token_urlsafe(32))


def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def hash_password(password):
    return hasher.hash(password)


def verify_password(password, encoded):
    try:
        return hasher.verify(encoded, password)
    except (VerificationError, InvalidHashError):
        return False


def revoke_session(request, db):
    token = request.cookies.get(COOKIE)
    if token:
        db.execute(delete(Session).where(Session.token_hash == token_hash(token)))


def start_session(request, response, db, user):
    settings = get_settings()
    revoke_session(request, db)
    db.execute(delete(Session).where(Session.expires_at <= utc_now()))
    token = secrets.token_urlsafe(32)
    db.add(Session(user_id=user.id, token_hash=token_hash(token),
                   expires_at=utc_now() + timedelta(hours=settings.session_hours)))
    db.commit()
    response.set_cookie(COOKIE, token, httponly=True, secure=settings.cookie_secure,
                        samesite="lax", max_age=settings.session_hours * 3600, path="/")


def current_user(request: Request, db: DBSession = Depends(get_db)):
    token = request.cookies.get(COOKIE)
    if token and len(token) <= 100:
        user = db.scalar(select(User).join(Session, Session.user_id == User.id)
                         .where(Session.token_hash == token_hash(token), Session.expires_at > utc_now()))
        if user:
            return user
    raise HTTPException(401, "Please sign in to continue.")
