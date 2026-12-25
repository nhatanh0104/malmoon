from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, func, select

from app.db import get_session
from app.models import Activity, VocabCard
from app.services import srs

router = APIRouter(prefix="/api/vocab", tags=["vocab"])


class NewCard(BaseModel):
    ko: str
    en: str
    example: str = ""
    source: str = ""


class Review(BaseModel):
    grade: str  # again | hard | good | easy


@router.post("")
def add_cards(cards: list[NewCard], session: Session = Depends(get_session)) -> dict:
    added = 0
    for c in cards:
        if session.exec(select(VocabCard).where(VocabCard.ko == c.ko)).first():
            continue
        session.add(VocabCard(**c.model_dump()))
        added += 1
    session.commit()
    return {"added": added, "skipped": len(cards) - added}


@router.get("")
def list_cards(session: Session = Depends(get_session)) -> list[VocabCard]:
    return list(session.exec(select(VocabCard).order_by(VocabCard.id.desc())).all())


@router.get("/due")
def due_cards(session: Session = Depends(get_session)) -> list[VocabCard]:
    return list(session.exec(select(VocabCard).where(VocabCard.due <= date.today()).order_by(VocabCard.due, VocabCard.id)).all())


@router.get("/due/count")
def due_count(session: Session = Depends(get_session)) -> int:
    return session.exec(select(func.count()).select_from(VocabCard).where(VocabCard.due <= date.today())).one()


@router.post("/{card_id}/review")
def review(card_id: int, req: Review, session: Session = Depends(get_session)) -> VocabCard:
    card = session.get(VocabCard, card_id)
    if not card:
        raise HTTPException(404, "Card not found")
    if req.grade not in srs.GRADES:
        raise HTTPException(400, f"grade must be one of {list(srs.GRADES)}")
    card.ease, card.interval, card.reps, card.due = srs.schedule(card.ease, card.interval, card.reps, req.grade)
    session.add(card)
    session.add(Activity(kind="review"))
    session.commit()
    session.refresh(card)
    return card


@router.delete("/{card_id}")
def delete(card_id: int, session: Session = Depends(get_session)) -> dict:
    card = session.get(VocabCard, card_id)
    if card:
        session.delete(card)
        session.commit()
    return {"ok": True}
