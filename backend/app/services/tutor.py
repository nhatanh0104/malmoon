"""Conversational tutor: free talk, role-play missions, and ideas for when you're stuck."""

import logging
from concurrent.futures import ThreadPoolExecutor

from botocore.exceptions import BotoCoreError, ClientError
from pydantic import BaseModel, Field

from app.config import settings
from app.services import llm
from app.services.speech import hangul_syllables
from app.services.missions import Mission

log = logging.getLogger(__name__)

TUTOR_SYSTEM = """You are a friendly Korean conversation partner and tutor for one adult learner.
Learner level: {level}.
- Reply mostly in Korean, 1-3 short sentences, using words the learner can handle.
  Sound like a real person talking, with everyday spoken forms and reactions (아 진짜요?, 근데, 그쵸). Keep the conversation going with a question.
- Use 해요체 unless the learner or your role calls for something else.
- The learner's message came from speech recognition, so ignore spacing/punctuation issues.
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
    goals_done: list[int] = Field(default=[], description="Role-play only: numbers of the goals achieved so far")


class Turn(TutorReply):
    correction: str = ""  # empty if the learner's message was fine
    corrected_ko: str = ""


CHECK_SYSTEM = """You check one spoken Korean sentence from a learner for grammar mistakes. Most sentences are fine.
It came from speech recognition, so ignore spacing and punctuation.

These are NOT mistakes. Never report them:
- particles left out or kept (밥 먹었어요 and 밥을 먹었어요 are both fine), sentence fragments, short answers
- any speech level: 해요체, 합니다체 and 반말 are all fine, whatever the partner used
- anything a Korean speaker could say, even if another wording is shorter, clearer, more polite or more common

These ARE mistakes:
- the wrong particle (도서관에서 가요 → 도서관에 가요; 카페에 일해요 → 카페에서 일해요; 영화가 봐요 → 영화를 봐요)
- a verb or adjective conjugated wrongly, above all irregular ones: ㅂ (덥어요 → 더워요), ㄷ (묻어요 → 물어요, to ask), 르 (모르어요 → 몰라요), ㅡ (쓰어요 → 써요)
- 안/못 before a noun + 하다 verb (안 운동해요 → 운동 안 해요)
- the wrong number system: native numbers for hours, ages with 살, and counters (이 시 → 두 시; 셋 살 → 세 살), Sino-Korean for minutes, dates and money
- a tense that contradicts a time word, the wrong counter, or the wrong word for the meaning
- 좋아하다 with 이/가 for the thing liked, or 좋다 with 을/를
- -아서/어서 before a command or suggestion (→ -(으)니까), or a missing honorific the listener would find rude

Check every particle, verb ending, number and counter before deciding."""


class Check(BaseModel):
    checked: str = Field(description="Go through the sentence phrase by phrase. For each verb: dictionary form → correct form, compared letter by letter with what they said. For each number: the right number system. For each particle: does this verb take it? Under 80 words")
    has_mistake: bool = Field(description="True only if a Korean speaker would call it wrong, not merely improvable")
    corrected_ko: str = Field(default="", description="The learner's sentence with only the mistake fixed; empty if no mistake")
    explanation: str = Field(default="", description="One short English sentence naming the mistake and the fix; empty if no mistake")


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


def _only_adds_particles(said: str, corrected: str) -> bool:
    """True if the "correction" is the same sentence, or just puts back particles that speech normally drops."""
    left = hangul_syllables(said)
    extra = []
    for ch in hangul_syllables(corrected):
        if left and ch == left[0]:
            left.pop(0)
        else:
            extra.append(ch)
    return not left and set(extra) <= set("을를이가은는에")


def check(user_text: str, partner_said: str = "") -> tuple[str, str]:
    """(explanation, corrected sentence) for a real mistake, or two empty strings.

    Kept apart from the reply: asked for both at once, the model "corrected" about half of all good sentences.
    """
    context = f"Their partner had just said: {partner_said}\n" if partner_said else ""
    c = llm.ask_json(f"{context}The learner said: {user_text}", Check, CHECK_SYSTEM, tier="smart", temperature=0)
    fixed = c.corrected_ko.replace("*", "").strip()
    if not c.has_mistake or not hangul_syllables(fixed) or _only_adds_particles(user_text, fixed):
        return "", ""
    return c.explanation.replace("*", "") or f"Say: {fixed}", fixed


def chat(history: list[dict], user_text: str, topic: str = "", mission: Mission | None = None) -> Turn:
    system = TUTOR_SYSTEM.format(level=settings.level, topic=_context(topic, mission))
    partner_said = history[-1]["content"] if history and history[-1]["role"] == "assistant" else ""
    with ThreadPoolExecutor(2) as pool:  # side by side, so checking adds little waiting
        checking = pool.submit(check, user_text, partner_said)
        reply = llm.ask_json(user_text, TutorReply, system, tier="smart", history=history)
        try:
            correction, corrected_ko = checking.result()
        except (llm.LLMError, BotoCoreError, ClientError):
            log.warning("Grammar check failed; replying without it", exc_info=True)
            correction, corrected_ko = "", ""
    return Turn(**reply.model_dump(), correction=correction, corrected_ko=corrected_ko)


def suggest(history: list[dict], topic: str, mission: Mission | None) -> list[Suggestion]:
    """Ideas for a learner who is stuck: things to say next, from easy to more ambitious."""
    lines = "\n".join(f"{'Partner' if m['role'] == 'assistant' else 'Learner'}: {m['content']}" for m in history[-8:])
    system = (
        f"You help a Korean learner (level: {settings.level}) who is stuck in a spoken conversation. "
        f"Suggest natural things to say next, matching the partner's speech level, from easy to more ambitious."
    )
    context = f"Scene: {mission.scene} Goals: {'; '.join(mission.goals)}" if mission else f"Topic: {topic or 'free talk'}"
    return llm.ask_json(f"{context}\n\n{lines}", Suggestions, system, tier="fast").options[:3]
