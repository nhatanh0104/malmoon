"""Conversational tutor: free talk, role-play missions, and ideas for when you're stuck."""

from pydantic import BaseModel, Field

from app.config import settings
from app.services import llm
from app.services.speech import hangul_syllables
from app.services.missions import Mission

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

MISSION = """This is a role-play. You are {role}. Scene: {scene}
Stay in character in reply_ko. Do not do the learner's part for them or list the goals.
The learner's goals, numbered from 0:
{goals}
In goals_done, list the numbers of every goal the learner has achieved so far in the whole conversation, judging only what THEY said."""


class TutorReply(BaseModel):
    reply_ko: str
    reply_en: str
    correction: str = Field(default="", description="Empty if the learner's message was fine")
    corrected_ko: str = Field(default="", description="Corrected Korean sentence only; empty if no correction")
    goals_done: list[int] = Field(default=[], description="Role-play only: numbers of the goals achieved so far")


class Suggestion(BaseModel):
    ko: str
    en: str


class Suggestions(BaseModel):
    options: list[Suggestion] = Field(description="Exactly 3 short, different replies the learner could say next")


def _context(topic: str, mission: Mission | None) -> str:
    if mission:
        goals = "\n".join(f"{i}. {g}" for i, g in enumerate(mission.goals))
        return MISSION.format(role=mission.role, scene=mission.scene, goals=goals)
    return f"Conversation topic the learner chose: {topic}" if topic else ""


def chat(history: list[dict], user_text: str, topic: str = "", mission: Mission | None = None) -> TutorReply:
    system = TUTOR_SYSTEM.format(level=settings.level, topic=_context(topic, mission))
    reply = llm.ask_json(user_text, TutorReply, system, tier="smart", history=history)
    reply.correction = reply.correction.replace("**", "")
    if not reply.correction or not hangul_syllables(reply.corrected_ko):
        reply.corrected_ko = ""
    return reply


def suggest(history: list[dict], topic: str, mission: Mission | None) -> list[Suggestion]:
    """Ideas for a learner who is stuck: things to say next, from easy to more ambitious."""
    lines = "\n".join(f"{'Partner' if m['role'] == 'assistant' else 'Learner'}: {m['content']}" for m in history[-8:])
    system = (
        f"You help a Korean learner (level: {settings.level}) who is stuck in a spoken conversation. "
        f"Suggest natural things to say next, matching the partner's speech level, from easy to more ambitious."
    )
    context = f"Scene: {mission.scene} Goals: {'; '.join(mission.goals)}" if mission else f"Topic: {topic or 'free talk'}"
    return llm.ask_json(f"{context}\n\n{lines}", Suggestions, system, tier="fast").options[:3]
