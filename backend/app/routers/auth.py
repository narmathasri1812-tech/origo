from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session as DBSession
from app.core.config import get_settings
from app.core.security import (COOKIE, DUMMY_HASH, current_user, hash_password,
                               verify_password, start_session, revoke_session)
from app.db.session import get_db
from app.models import User, StudentProfile
from app.schemas.auth import RegisterIn, LoginIn, UserOut
from app.services.rate_limit import throttle

router = APIRouter(prefix="/auth", tags=["Authentication"])


def limit(request, operation):
    throttle((operation, request.client.host if request.client else "unknown"))


@router.post("/register", response_model=UserOut, status_code=201)
def register(data: RegisterIn, request: Request, response: Response, db: DBSession = Depends(get_db)):
    limit(request, "register")
    email = str(data.email).lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "An account with this email already exists. Sign in instead.")
    user = User(full_name=data.full_name, email=email, password_hash=hash_password(data.password))
    try:
        db.add(user)
        db.flush()
        db.add(StudentProfile(user_id=user.id, full_name=user.full_name))
        start_session(request, response, db, user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "An account with this email already exists. Sign in instead.")
    return user


@router.post("/login", response_model=UserOut)
def login(data: LoginIn, request: Request, response: Response, db: DBSession = Depends(get_db)):
    limit(request, "login")
    user = db.scalar(select(User).where(User.email == str(data.email).lower()))
    valid = verify_password(data.password, user.password_hash if user else DUMMY_HASH)
    if not user or not valid:
        raise HTTPException(401, "Email or password is incorrect.")
    start_session(request, response, db, user)
    return user


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response, db: DBSession = Depends(get_db)):
    revoke_session(request, db)
    db.commit()
    response.delete_cookie(COOKIE, path="/", httponly=True, secure=get_settings().cookie_secure, samesite="lax")


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user
