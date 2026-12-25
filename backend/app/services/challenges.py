"""LLM content and feedback for the short challenges: catch-the-sound dictation, quick response, and timed retelling."""

import io
import random
import wave

from pydantic import BaseModel, Field

from app.config import settings
from app.services import llm
from app.services.quick_prompts import PROMPTS
from app.services.reductions import REDUCTIONS, contains
from app.services.speech import hangul_syllables

SYSTEM = """You coach one adult learner in everyday spoken Korean. Learner level: {level}.
Use Korean the way people in Seoul really talk today, not textbook or written style.
Explanations are in short, plain English. Plain text only: no markdown."""


def _system() -> str:
    return SYSTEM.format(level=settings.level)


class Sentence(BaseModel):
    form: str = Field(description="The spoken form you were given, copied exactly")
    ko: str = Field(description="One natural spoken sentence, 4-9 words, using the form exactly once, unchanged")
    en: str


class SentenceSet(BaseModel):
    items: list[Sentence]


class DictationItem(BaseModel):
    ko: str
    en: str
    blank: str  # reduced form to catch, occurs once in ko
    full: str
    note: str


class QuickPrompt(BaseModel):
    ko: str
    en: str
    who: str
    casual: bool  # the learner should reply in 반말


class QuickFeedback(BaseModel):
    works: bool = Field(description="true if a Korean listener would understand it and find the reply fitting")
    comment: str = Field(description="One short, specific sentence: what worked, or the single most useful fix")
    natural_ko: str = Field(description="What a native speaker would naturally reply here, keeping the learner's meaning")
    natural_en: str


class Chunk(BaseModel):
    ko: str
    en: str


class RetellFeedback(BaseModel):
    comment: str = Field(description="1-2 sentences: one thing done well and the most important fix")
    better_ko: str = Field(description="The learner's own message in natural spoken Korean, same content, same speech level (keep 요 if they used it), similar length")
    better_en: str
    chunks: list[Chunk] = Field(description="Exactly 3 short reusable phrases from better_ko to use in the next round")


def to_items(sentences: list[Sentence], forms: list[str]) -> list[DictationItem]:
    """Keep sentences that really use a requested form exactly once, and attach the checked explanation."""
    return [
        DictationItem(ko=s.ko, en=s.en, blank=s.form, full=REDUCTIONS[s.form][0], note=REDUCTIONS[s.form][1])
        for s in sentences
        if s.form in forms and s.ko.count(s.form) == 1 and contains(s.ko, s.form)
    ]


def dictation() -> list[DictationItem]:
    forms = random.sample(list(REDUCTIONS), 8)
    prompt = (
        f"Write one listening sentence for each of these reduced spoken forms: {', '.join(forms)}. "
        "Each form must appear as its own word, with nothing attached to it. "
        "Make each sentence something a person would really say to someone, mix 반말 and 해요체, and vary the situations."
    )
    items = to_items(llm.ask_json(prompt, SentenceSet, _system(), tier="smart").items, forms)[:6]
    if len(items) < 3:
        raise llm.LLMError("Couldn't build a good listening set. Please try again.")
    return items


def quick_prompts(n: int = 5) -> list[QuickPrompt]:
    return [QuickPrompt(ko=ko, en=en, who=who, casual=casual) for ko, en, who, casual in random.sample(PROMPTS, n)]


def quick_feedback(prompt_ko: str, who: str, casual: bool, answer: str) -> QuickFeedback:
    prompt = (
        f"{who} said to the learner: {prompt_ko}\nExpected speech level: {'반말' if casual else '해요체'}\n"
        f"The learner replied out loud (from speech recognition, so ignore spacing and punctuation): {answer}\n"
        "Judge it as spoken conversation. Short answers and fragments are fine if a native speaker would say them."
    )
    return llm.ask_json(prompt, QuickFeedback, _system(), tier="smart")


def retell_feedback(topic: str, text: str) -> RetellFeedback:
    prompt = (
        f"Topic: {topic}\nThe learner spoke freely and will say it again, faster, in the next round.\n"
        f"Transcript (from speech recognition, so ignore spacing and punctuation): {text}\n"
        "Fix the errors so they don't get practised in, but keep it within the learner's reach."
    )
    return llm.ask_json(prompt, RetellFeedback, _system(), tier="smart")


def wav_seconds(wav: bytes) -> float:
    try:
        with wave.open(io.BytesIO(wav)) as w:
            return w.getnframes() / w.getframerate()
    except (wave.Error, EOFError):
        return 0.0


def syllables_per_minute(text: str, seconds: float) -> int:
    """Speech rate including pauses, so hesitating less raises it too."""
    return round(len(hangul_syllables(text)) / seconds * 60) if seconds >= 1 else 0
