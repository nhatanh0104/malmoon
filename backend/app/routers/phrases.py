from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from app.db import get_session
from app.models import VocabCard
from app.services import phrases

router = APIRouter(prefix="/api/phrases", tags=["phrases"])


@router.get("")
def list_phrases(session: Session = Depends(get_session)) -> dict:
    saved = set(session.exec(select(VocabCard.ko)).all())
    return {
        "categories": [dict(key=k, ko=ko, en=en, about=about) for k, (ko, en, about) in phrases.CATEGORIES.items()],
        "phrases": [p | {"saved": p["ko"] in saved} for p in phrases.PHRASES],
    }
