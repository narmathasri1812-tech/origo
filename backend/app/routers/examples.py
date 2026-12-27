from fastapi import APIRouter, Depends, HTTPException

from app.core.security import current_user

router = APIRouter(prefix="/examples", dependencies=[Depends(current_user)])

# Editorial examples only. Keep full briefs behind the session check.
briefs = {
    "revision": {
        "scope": "Build a topic list, record quiz attempts and schedule a shorter review interval for missed questions.",
        "evaluation": "Use a fixed set of quiz attempts to check that topics with repeated mistakes return sooner.",
    },
    "canteen": {
        "scope": "Aggregate daily meal counts by weekday. Compare a moving average with a forecast based on the last four matching weekdays.",
        "evaluation": "Reserve the final two weeks of counts and compare mean absolute error for both forecasts.",
    },
    "access": {
        "scope": "Map campus entrances, ramps and lifts. Let students exclude stairs and report a blocked route.",
        "evaluation": "Check ten routes against a campus walk-through and record any missing barriers or inaccessible entrances.",
    },
}


@router.get("/{slug}")
def read_example(slug: str):
    if slug not in briefs:
        raise HTTPException(404, "Example unavailable.")
    return briefs[slug]
