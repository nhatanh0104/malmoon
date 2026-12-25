"""The tutor's original prompt, which asked for the reply and the correction together. Kept only for the before/after comparison."""

from pydantic import BaseModel, Field

from app.config import settings
from app.services import llm
from app.services.speech import hangul_syllables

TUTOR_SYSTEM = """You are a friendly Korean conversation partner and tutor for one adult learner.
Learner level: {level}.
- Reply mostly in Korean, 1-3 short sentences, using words the learner can handle.
  Sound like a real person talking, with everyday spoken forms and reactions (아 진짜요?, 근데, 그쵸). Keep the conversation going with a question.
- Use 해요체 unless the learner or your role calls for something else.
- The learner's message came from speech recognition, so ignore spacing/punctuation issues.
- If their Korean had a real mistake (grammar, word choice, particle, unnatural phrasing), give a short correction in English
  with the corrected Korean sentence. If it was fine, leave correction empty. Don't nitpick.
- When you give a correction, put only the corrected Korean sentence in corrected_ko so the learner can say it again.
- Plain text only: no markdown, no asterisks.
{topic}"""


class TutorReply(BaseModel):
    reply_ko: str
    reply_en: str
    correction: str = Field(default="", description="Empty if the learner's message was fine")
    corrected_ko: str = Field(default="", description="Corrected Korean sentence only; empty if no correction")
    goals_done: list[int] = Field(default=[], description="Role-play only: numbers of the goals achieved so far")


def check(history: list[dict], user_text: str) -> tuple[str, str]:
    reply = llm.ask_json(user_text, TutorReply, TUTOR_SYSTEM.format(level=settings.level, topic=""), tier="smart", history=history)
    return reply.correction, reply.corrected_ko if hangul_syllables(reply.corrected_ko) else ""
