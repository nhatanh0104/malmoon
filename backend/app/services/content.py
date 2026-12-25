"""Daily lesson generation: LLM dialogues, simplified real news, weak-sound drills."""

import random
import re

import feedparser
from pydantic import BaseModel, Field

from app.config import settings
from app.services import llm, reductions, tips

RSS_FEEDS = [
    "https://www.yna.co.kr/rss/news.xml",  # Yonhap
    "https://fs.jtbc.co.kr/RSS/newsflash.xml",  # JTBC
]

SYSTEM = """You write Korean study material for one adult learner.
Learner level: {level}.
Write natural, current, everyday Korean as real people actually say or write it (not textbook-stiff),
with the contractions, fillers and reactions they use when talking (근데, 뭐, 진짜?, 그니까, ~거든요, ~잖아요),
but keep vocabulary and grammar within reach of the level, stretching slightly.
English translations are natural, not word-for-word."""


class Line(BaseModel):
    speaker: str = Field(description="Short name or role; for articles use '' ")
    ko: str
    en: str


class Vocab(BaseModel):
    ko: str = Field(description="Dictionary form")
    en: str
    example: str = Field(description="Short Korean example sentence using it")


class Grammar(BaseModel):
    pattern: str
    explanation: str = Field(description="1-2 sentences in English")
    example: str


class SpokenForm(BaseModel):
    form: str
    full: str
    note: str


class Question(BaseModel):
    q: str = Field(description="English question about the gist, answerable by listening only")
    options: list[str] = Field(description="3 short English options")
    answer: int = Field(description="0-based index of the correct option")


class LessonBody(BaseModel):
    title: str = Field(description="Korean title")
    title_en: str
    situation: str = Field(description="One English sentence setting the scene")
    lines: list[Line]
    vocab: list[Vocab]
    grammar: list[Grammar]
    spoken: list[SpokenForm] = Field(default=[], description="Always leave this empty")
    questions: list[Question] = []
    source_url: str = ""


def _system() -> str:
    return SYSTEM.format(level=settings.level)


def generate_dialogue(avoid_titles: list[str]) -> LessonBody:
    avoid = "; ".join(avoid_titles[-20:]) or "none"
    prompt = (
        "Create today's lesson: an 8-12 line conversation between 2 people in a realistic situation from daily life in Korea "
        "(e.g. ordering, transit, work chat, friends making plans, shopping, KakaoTalk-style talk). "
        "Pick a speech register that fits the relationship (해요체 by default, 반말 between close friends). "
        "Make it sound like two real people talking: short turns, reactions, fillers. Only spoken words: no stage directions or emoji. "
        "Include 5-8 vocab items or set phrases that Koreans use daily, 1-2 grammar points from the dialogue, "
        "and 2 gist questions. "
        f"Avoid these recent topics: {avoid}."
    )
    body = llm.ask_json(prompt, LessonBody, _system(), tier="fast")
    for line in body.lines:  # models still add "(standing up)", which would be read aloud and scored
        line.ko = re.sub(r"\s*\([^)]*\)\s*", " ", line.ko).strip()
    body.lines = [line for line in body.lines if line.ko]
    body.spoken = [SpokenForm(**f) for f in reductions.find([line.ko for line in body.lines])]
    return body


def fetch_headline() -> tuple[str, str, str] | None:
    """(title, summary, link) of a random recent Korean news item, or None if feeds are down."""
    entries = []
    for url in RSS_FEEDS:
        feed = feedparser.parse(url)
        entries += [e for e in feed.entries[:20] if e.get("title")]
    if not entries:
        return None
    e = random.choice(entries)
    return e.title, e.get("summary", ""), e.get("link", "")


def generate_article() -> LessonBody:
    item = fetch_headline()
    if item is None:
        raise llm.LLMError("Couldn't reach Korean news feeds right now")
    title, summary, link = item
    prompt = (
        "Rewrite this real Korean news item as a short simplified article (5-8 sentences, one sentence per line, speaker ''). "
        "Keep the facts; use simple 합니다/해요 style news language suitable for the level; explain context briefly if needed. "
        "Add 5-8 vocab, 1-2 grammar points and 2 gist questions.\n\n"
        f"Headline: {title}\nSummary: {summary}"
    )
    body = llm.ask_json(prompt, LessonBody, _system(), tier="smart")
    body.source_url = link
    return body


def generate_drill(weak: list[dict]) -> LessonBody:
    """Practice sentences for the learner's weak sounds. The model only writes sentences; the how-to comes from fixed rules."""
    # The words matter as much as the sound: 교 is tense in 학교 but not in 교실.
    targets = "; ".join(f"{w['unit']} as in {', '.join(w['words'][:3])}" if w["words"] else w["unit"] for w in weak)
    prompt = (
        f"The learner mispronounced these Korean sounds: {targets}. Write 5 short natural sentences (speaker ''), "
        "ordered easy to harder. Each must contain at least one of those example words, or another form of it. "
        "Vocab: those words and others from the sentences with the same sounds. "
        "Do not explain pronunciation anywhere. Leave grammar empty and put 'Practice sentences' in situation."
    )
    body = llm.ask_json(prompt, LessonBody, _system(), tier="smart")
    body.situation = tips.drill_guide(weak) or "Listen to each sentence, then copy its rhythm."
    body.grammar = []
    return body
