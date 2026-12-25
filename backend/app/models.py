from datetime import UTC, date, datetime

from sqlmodel import JSON, Column, Field, SQLModel


def now() -> datetime:
    return datetime.now(UTC)


def local_day(utc: datetime) -> date:
    """Local calendar day of a stored `created_at` (SQLite returns UTC values without tzinfo)."""
    return (utc if utc.tzinfo else utc.replace(tzinfo=UTC)).astimezone().date()


class Lesson(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    day: date = Field(index=True)
    kind: str = "dialogue"  # dialogue | article | drill
    title: str
    level: str
    body: dict = Field(sa_column=Column(JSON))  # see content.LessonBody
    created_at: datetime = Field(default_factory=now)


class Attempt(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    lesson_id: int | None = Field(default=None, foreign_key="lesson.id")
    reference_text: str
    recognized_text: str = ""
    accuracy: float
    fluency: float
    completeness: float
    pron_score: float
    words: list = Field(sa_column=Column(JSON))  # compact per-word/syllable scores
    feedback: str = ""
    method: str = "azure"  # azure: pronunciation scores | match: share of words understood (fluency unused)
    created_at: datetime = Field(default_factory=now, index=True)


class Mistake(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    attempt_id: int = Field(foreign_key="attempt.id", index=True)
    word: str
    unit: str  # the syllable (or phoneme) that was weak
    unit_kind: str  # syllable | phoneme | word
    error_type: str  # Mispronunciation | Omission | Insertion | LowScore
    score: float
    created_at: datetime = Field(default_factory=now)


class VocabCard(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    ko: str = Field(index=True, unique=True)
    en: str
    example: str = ""
    source: str = ""
    ease: float = 2.5
    interval: int = 0  # days
    reps: int = 0
    due: date = Field(default_factory=date.today, index=True)
    created_at: datetime = Field(default_factory=now)


class ChatSession(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    topic: str = ""
    mission: str = ""  # missions.Mission.id, empty for free talk
    goals_done: str = ""  # comma-separated goal indexes
    created_at: datetime = Field(default_factory=now)


class ChatMessage(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    session_id: int = Field(foreign_key="chatsession.id", index=True)
    role: str  # user | assistant
    ko: str
    en: str = ""
    correction: str = ""
    corrected_ko: str = ""  # on user messages: the sentence to say again
    created_at: datetime = Field(default_factory=now)


class Activity(SQLModel, table=True):
    """One finished exercise that has no table of its own; drives the daily plan and streak."""

    id: int | None = Field(default=None, primary_key=True)
    day: date = Field(default_factory=date.today, index=True)
    kind: str  # listen | roleplay | dictation | quick | retell | review | mission
    score: float = 0  # dictation/quick: percent, retell: syllables per minute
    created_at: datetime = Field(default_factory=now)
