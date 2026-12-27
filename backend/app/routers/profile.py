from fastapi import APIRouter, Depends, HTTPException
from collections import Counter
from app.models.discovery import Recommendation
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.security import current_user
from app.db.session import get_db
from app.models import StudentProfile, User
from app.schemas.profile import ProfileIn, ProfileOut

router = APIRouter(prefix="/profile", tags=["Profile"])


@router.get("", response_model=ProfileOut)
def get_profile(user: User = Depends(current_user), db: Session = Depends(get_db)):
    profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    return ProfileOut.model_validate(profile, from_attributes=True) if profile else ProfileOut(full_name=user.full_name)


@router.put("", response_model=ProfileOut)
def update_profile(data: ProfileIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    if profile is None:
        profile = StudentProfile(user_id=user.id)
        db.add(profile)
    for key, value in data.model_dump(mode="json").items():
        setattr(profile, key, value)
    if data.full_name:
        user.full_name = data.full_name
    db.commit()
    db.refresh(profile)
    return ProfileOut.model_validate(profile, from_attributes=True)


@router.post("/analyze")
def analyze_profile(user: User = Depends(current_user), db: Session = Depends(get_db)):
    profile = get_profile(user, db)
    if not profile.skills:
        raise HTTPException(422, "Save at least one technical skill to review your learning priorities.")
    skills = {s.name.casefold(): s for s in profile.skills}
    strengths = [s.name for s in skills.values() if s.proficiency != "Beginner"]
    learning = [s.name for s in skills.values() if s.proficiency == "Beginner"]
    batch = db.scalar(select(Recommendation).where(Recommendation.user_id == user.id)
                      .order_by(Recommendation.id.desc()))
    needed, names = Counter(), {}
    if batch:
        for idea in batch.result:
            for name in idea["skills"]:
                names[name.casefold()] = name
            needed.update({name.casefold() for name in idea["skills"]})
    gaps = [names[key] for key, count in needed.most_common() if key not in skills]
    priorities = sorted(learning + gaps, key=lambda name: -needed[name.casefold()])[:3]
    return {"strengths": strengths, "gaps": gaps, "priorities": priorities,
            "basis": batch.model_version if batch else None}
