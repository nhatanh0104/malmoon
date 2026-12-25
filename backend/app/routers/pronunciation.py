import logging
from dataclasses import asdict

from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlmodel import Session

from app.config import settings
from app.db import get_session
from app.models import Attempt, Mistake
from app.services import match, speech, tips, transcribe

router = APIRouter(prefix="/api/pronunciation", tags=["pronunciation"])


log = logging.getLogger("uvicorn.error")
_azure_down = False  # set after a rejected key so we don't retry it on every line; cleared by a restart


def azure_scoring() -> bool:
    return bool(settings.azure_speech_key) and not _azure_down


def _score(wav: bytes, reference: str, heard: str) -> tuple[speech.Assessment, str, str]:
    """(assessment, feedback, method). Azure scores syllables; without it we check which words were understood."""
    global _azure_down
    if not _azure_down:
        try:
            result = speech.assess(wav, reference)
            return result, tips.feedback(result), "azure"
        except speech.AzureUnavailable as e:
            _azure_down = True
            log.warning("Syllable scoring is off, checking words with Amazon Transcribe instead. %s", e)
    heard = heard or transcribe.transcribe(wav)
    if not heard:
        raise speech.SpeechError("We heard sound but couldn't make out any Korean. Try again a little louder and closer to the mic.")
    result = match.compare(reference, heard)
    return result, match.feedback(result), "match"


@router.post("/assess")
def assess(
    audio: UploadFile = File(..., description="16 kHz mono WAV"),
    reference_text: str = Form(...),
    lesson_id: int | None = Form(None),
    heard: str = Form("", description="Live transcript, if there is one"),
    session: Session = Depends(get_session),
) -> dict:
    result, feedback, method = _score(audio.file.read(), reference_text, heard.strip())
    words = [asdict(w) for w in result.words]
    attempt = Attempt(
        lesson_id=lesson_id,
        reference_text=reference_text,
        recognized_text=result.recognized_text,
        accuracy=result.accuracy,
        fluency=result.fluency,
        completeness=result.completeness,
        pron_score=result.pron_score,
        words=words,
        feedback=feedback,
        method=method,
    )
    session.add(attempt)
    session.flush()
    # Whole words tell us nothing about sounds, so only Azure results feed the weak-sound list.
    for m in speech.weak_units(result) if method == "azure" else []:
        session.add(Mistake(attempt_id=attempt.id, **m))
    session.commit()
    session.refresh(attempt)
    return attempt.model_dump()
