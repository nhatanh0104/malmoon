from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field
from sqlmodel import Session

from app.db import get_session
from app.models import Activity
from app.services import challenges, transcribe

router = APIRouter(prefix="/api/challenges", tags=["challenges"])


class Done(BaseModel):
    kind: str
    score: float = Field(ge=0)


@router.post("/dictation")
def dictation() -> list[challenges.DictationItem]:
    return challenges.dictation()


@router.post("/quick")
def quick() -> list[challenges.QuickPrompt]:
    return challenges.quick_prompts()


def _heard(audio: UploadFile | None, text: str) -> tuple[str, float]:
    """(what the learner said, seconds of audio); typed text skips speech recognition."""
    wav = audio.file.read() if audio else b""
    said = text.strip() or (transcribe.transcribe(wav) if wav else "")
    if not said:
        raise HTTPException(422, "Didn't catch that. Please try speaking again.")
    return said, challenges.wav_seconds(wav) if wav else 0.0


@router.post("/quick/answer")
def quick_answer(
    prompt_ko: str = Form(...),
    who: str = Form(""),
    casual: bool = Form(False),
    text: str = Form(""),
    audio: UploadFile | None = File(None),
) -> dict:
    said, _ = _heard(audio, text)
    return {"heard": said, **challenges.quick_feedback(prompt_ko, who, casual, said).model_dump()}


@router.post("/retell")
def retell(topic: str = Form(...), round: int = Form(..., ge=1, le=3), audio: UploadFile = File(...), text: str = Form("")) -> dict:
    said, seconds = _heard(audio, text)
    feedback = challenges.retell_feedback(topic, said).model_dump() if round == 1 else None
    return {"heard": said, "rate": challenges.syllables_per_minute(said, seconds), "feedback": feedback}


@router.post("/done")
def done(req: Done, session: Session = Depends(get_session)) -> dict:
    if req.kind not in ("listen", "dictation", "quick", "retell", "roleplay"):
        raise HTTPException(400, "Unknown challenge")
    session.add(Activity(kind=req.kind, score=req.score))
    session.commit()
    return {"ok": True}
