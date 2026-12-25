from datetime import date

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlmodel import Session, select

from app.config import settings
from app.db import get_session
from app.models import Lesson
from app.services import content, llm, tts

router = APIRouter(prefix="/api", tags=["lessons"])


def _save(session: Session, kind: str, body: content.LessonBody) -> Lesson:
    lesson = Lesson(day=date.today(), kind=kind, title=body.title, level=settings.level, body=body.model_dump())
    session.add(lesson)
    session.commit()
    session.refresh(lesson)
    return lesson


def create_lesson(session: Session, kind: str) -> Lesson:
    if kind == "article":
        return _save(session, "article", content.generate_article())
    recent = session.exec(select(Lesson.title).order_by(Lesson.id.desc()).limit(20)).all()
    return _save(session, "dialogue", content.generate_dialogue(list(recent)))


@router.get("/lessons/today")
def today(session: Session = Depends(get_session)) -> Lesson:
    existing = session.exec(
        select(Lesson).where(Lesson.day == date.today(), Lesson.kind != "drill").order_by(Lesson.id)
    ).first()
    if existing:
        return existing
    if date.today().weekday() == 6:  # Sunday: real-article day
        try:
            return create_lesson(session, "article")
        except llm.LLMError:
            pass  # feeds down → regular dialogue
    return create_lesson(session, "dialogue")


@router.post("/lessons/new")
def new_lesson(kind: str = "dialogue", session: Session = Depends(get_session)) -> Lesson:
    if kind not in ("dialogue", "article"):
        raise HTTPException(400, "kind must be dialogue or article")
    return create_lesson(session, kind)


@router.get("/lessons")
def list_lessons(limit: int = 30, session: Session = Depends(get_session)) -> list[Lesson]:
    return list(session.exec(select(Lesson).order_by(Lesson.id.desc()).limit(limit)).all())


@router.get("/lessons/{lesson_id}")
def get_lesson(lesson_id: int, session: Session = Depends(get_session)) -> Lesson:
    lesson = session.get(Lesson, lesson_id)
    if not lesson:
        raise HTTPException(404, "Lesson not found")
    return lesson


@router.get("/tts")
def speak(text: str, speed: Literal["75", "80", "100", "120"] = "100", voice: Literal["a", "b"] = "a") -> FileResponse:
    if not text.strip() or len(text) > 1000:
        raise HTTPException(400, "text must be 1-1000 characters")
    return FileResponse(tts.synthesize(text, int(speed), voice), media_type="audio/mpeg")
