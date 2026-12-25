from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlmodel import Session, select

from app.db import get_session
from app.models import Activity, ChatMessage, ChatSession
from app.services import missions, transcribe, tutor

router = APIRouter(prefix="/api/tutor", tags=["tutor"])

OPENER = "안녕하세요! 오늘 뭐 이야기하고 싶어요?"


class NewSession(BaseModel):
    topic: str = ""
    mission: str = ""


def _messages(session: Session, chat_id: int) -> list[ChatMessage]:
    return list(session.exec(select(ChatMessage).where(ChatMessage.session_id == chat_id).order_by(ChatMessage.id)).all())


def _goals(chat: ChatSession) -> set[int]:
    return {int(i) for i in chat.goals_done.split(",") if i}


@router.get("/missions")
def list_missions(session: Session = Depends(get_session)) -> list[dict]:
    cleared = {
        c.mission
        for c in session.exec(select(ChatSession).where(ChatSession.mission != "")).all()
        if c.mission in missions.BY_ID and len(_goals(c)) == len(missions.BY_ID[c.mission].goals)
    }
    return [m.model_dump(exclude={"role"}) | {"cleared": m.id in cleared} for m in missions.MISSIONS]


@router.post("/sessions")
def new_session(req: NewSession, session: Session = Depends(get_session)) -> dict:
    mission = missions.BY_ID.get(req.mission)
    if req.mission and not mission:
        raise HTTPException(404, "Mission not found")
    chat = ChatSession(topic=mission.title if mission else req.topic, mission=req.mission)
    session.add(chat)
    session.flush()
    ko, en = (mission.opener, mission.opener_en) if mission else (OPENER, "Hi! What would you like to talk about today?")
    session.add(ChatMessage(session_id=chat.id, role="assistant", ko=ko, en=en))
    session.commit()
    return {"session": chat, "messages": _messages(session, chat.id)}


@router.get("/sessions")
def list_sessions(session: Session = Depends(get_session)) -> list[ChatSession]:
    return list(session.exec(select(ChatSession).order_by(ChatSession.id.desc()).limit(20)).all())


@router.get("/sessions/{chat_id}")
def get_session_messages(chat_id: int, session: Session = Depends(get_session)) -> dict:
    chat = session.get(ChatSession, chat_id)
    if not chat:
        raise HTTPException(404, "Session not found")
    return {"session": chat, "messages": _messages(session, chat_id)}


@router.post("/sessions/{chat_id}/suggest")
def suggest(chat_id: int, session: Session = Depends(get_session)) -> list[tutor.Suggestion]:
    chat = session.get(ChatSession, chat_id)
    if not chat:
        raise HTTPException(404, "Session not found")
    history = [{"role": m.role, "content": m.ko} for m in _messages(session, chat_id)]
    return tutor.suggest(history, chat.topic, missions.BY_ID.get(chat.mission))


@router.post("/sessions/{chat_id}/turn")
def turn(
    chat_id: int,
    audio: UploadFile | None = File(None),
    text: str = Form(""),
    session: Session = Depends(get_session),
) -> dict:
    chat = session.get(ChatSession, chat_id)
    if not chat:
        raise HTTPException(404, "Session not found")
    user_text = text.strip() or (transcribe.transcribe(audio.file.read()) if audio else "")
    if not user_text:
        raise HTTPException(422, "Didn't catch that — try speaking again.")

    mission = missions.BY_ID.get(chat.mission)
    history = [{"role": m.role, "content": m.ko} for m in _messages(session, chat_id)]
    # Messages API needs the first turn to be the user's; fold the opener into context.
    if history and history[0]["role"] == "assistant":
        history = [{"role": "user", "content": "(시작)"}, *history]
    reply = tutor.chat(history, user_text, chat.topic, mission)

    if mission:
        before = _goals(chat)
        # Goals never un-complete, even if the model forgets one later.
        now_done = before | {i for i in reply.goals_done if 0 <= i < len(mission.goals)}
        chat.goals_done = ",".join(map(str, sorted(now_done)))
        session.add(chat)
        if len(now_done) == len(mission.goals) > len(before):
            session.add(Activity(kind="mission"))

    user_msg = ChatMessage(session_id=chat_id, role="user", ko=user_text, correction=reply.correction, corrected_ko=reply.corrected_ko)
    bot_msg = ChatMessage(session_id=chat_id, role="assistant", ko=reply.reply_ko, en=reply.reply_en)
    session.add(user_msg)
    session.add(bot_msg)
    session.commit()
    session.refresh(user_msg)
    session.refresh(bot_msg)
    session.refresh(chat)
    return {"session": chat, "user": user_msg, "assistant": bot_msg}
