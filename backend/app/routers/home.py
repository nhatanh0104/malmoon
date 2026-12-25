from datetime import date, timedelta

from fastapi import APIRouter, Depends
from sqlmodel import Session, func, select

from app.db import get_session
from app.models import Activity, Attempt, ChatMessage, VocabCard, local_day
from app.routers.stats import active_days, streak
from app.services import phrases

router = APIRouter(prefix="/api/home", tags=["home"])

SHADOW_GOAL = 5
TALK_GOAL = 5
REVIEW_GOAL = 10


@router.get("")
def home(session: Session = Depends(get_session)) -> dict:
    today = date.today()
    kinds = dict(session.exec(select(Activity.kind, func.count()).where(Activity.day == today).group_by(Activity.kind)).all())
    lines = sum(local_day(t) == today for t in session.exec(select(Attempt.created_at)).all())
    turns = sum(local_day(t) == today for t in session.exec(select(ChatMessage.created_at).where(ChatMessage.role == "user")).all())
    due = session.exec(select(func.count()).select_from(VocabCard).where(VocabCard.due <= today)).one()
    reviewed = kinds.get("review", 0)
    challenges_done = sum(kinds.get(k, 0) for k in ("dictation", "quick", "retell"))
    # A short review queue shouldn't make the goal unreachable.
    review_goal = min(REVIEW_GOAL, reviewed + due)

    def step(key: str, done: int, goal: int) -> dict:
        return dict(key=key, done=min(done, goal), goal=goal)

    days = active_days(session)
    monday = today - timedelta(days=today.weekday())
    saved = set(session.exec(select(VocabCard.ko)).all())
    return dict(
        plan=[
            step("listen", kinds.get("listen", 0), 1),
            step("shadow", lines, SHADOW_GOAL),
            step("challenge", challenges_done, 1),
            step("talk", turns, TALK_GOAL),
            step("review", reviewed, review_goal),
        ],
        streak=streak(days, today),
        week=[dict(day=d.isoformat(), active=d in days) for d in (monday + timedelta(days=i) for i in range(7))],
        today=today.isoformat(),
        phrases=phrases.daily(today, saved),
    )
