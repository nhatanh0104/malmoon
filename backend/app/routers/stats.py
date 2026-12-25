from datetime import UTC, date, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, func, select

from app.config import settings
from app.db import get_session
from app.models import Activity, Attempt, ChatMessage, Lesson, Mistake, VocabCard, local_day
from app.services import content

router = APIRouter(prefix="/api/stats", tags=["stats"])


def streak(active_days: set[date], today: date) -> int:
    """Consecutive active days ending today (or yesterday, so the streak survives until you practice)."""
    day = today if today in active_days else today - timedelta(days=1)
    n = 0
    while day in active_days:
        n += 1
        day -= timedelta(days=1)
    return n


def active_days(session: Session) -> set[date]:
    """Local days with any practice."""
    stamps = [
        *session.exec(select(Attempt.created_at)).all(),
        *session.exec(select(ChatMessage.created_at).where(ChatMessage.role == "user")).all(),
    ]
    return {local_day(t) for t in stamps} | set(session.exec(select(Activity.day).distinct()).all())


def weak_units(session: Session, days: int = 30, limit: int = 10) -> list[dict]:
    since = datetime.now(UTC) - timedelta(days=days)
    rows = session.exec(
        select(Mistake.unit, Mistake.unit_kind, func.count(), func.avg(Mistake.score), func.group_concat(Mistake.word, "|"))
        .where(Mistake.created_at >= since)
        .group_by(Mistake.unit, Mistake.unit_kind)
        .order_by(func.count().desc())
        .limit(limit)
    ).all()
    return [
        dict(unit=u, kind=k, count=c, avg_score=round(a or 0, 1), words=sorted(set((ws or "").split("|")))[:5])
        for u, k, c, a, ws in rows
    ]


@router.get("")
def stats(session: Session = Depends(get_session)) -> dict:
    attempts = session.exec(select(Attempt).order_by(Attempt.created_at)).all()
    by_day: dict[str, list[Attempt]] = {}
    # The two methods measure different things, so never average them together.
    kind = "azure" if any(a.method == "azure" for a in attempts) else "match"
    for a in (a for a in attempts if a.method == kind):
        by_day.setdefault(local_day(a.created_at).isoformat(), []).append(a)
    timeline = [
        dict(
            day=d,
            attempts=len(xs),
            pron=round(sum(x.pron_score for x in xs) / len(xs), 1),
            accuracy=round(sum(x.accuracy for x in xs) / len(xs), 1),
            fluency=round(sum(x.fluency for x in xs) / len(xs), 1),
        )
        for d, xs in by_day.items()
    ]
    best = dict(session.exec(select(Activity.kind, func.max(Activity.score)).group_by(Activity.kind)).all())
    counts = dict(session.exec(select(Activity.kind, func.count()).group_by(Activity.kind)).all())
    return dict(
        timeline=timeline,
        score_kind=kind,
        weak_units=weak_units(session),
        streak=streak(active_days(session), date.today()),
        challenges=[dict(kind=k, count=counts.get(k, 0), best=best.get(k) or 0) for k in ("dictation", "quick", "retell")],
        missions_done=counts.get("mission", 0),
        total_attempts=len(attempts),
        cards_total=session.exec(select(func.count()).select_from(VocabCard)).one(),
        cards_due=session.exec(select(func.count()).select_from(VocabCard).where(VocabCard.due <= date.today())).one(),
    )


@router.post("/drill")
def drill(session: Session = Depends(get_session)) -> Lesson:
    weak = weak_units(session, limit=6)
    if not weak:
        raise HTTPException(400, "No pronunciation mistakes logged yet — shadow a few lines first.")
    body = content.generate_drill([w["unit"] for w in weak])
    lesson = Lesson(day=date.today(), kind="drill", title=body.title, level=settings.level, body=body.model_dump())
    session.add(lesson)
    session.commit()
    session.refresh(lesson)
    return lesson
