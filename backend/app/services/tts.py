"""Amazon Polly Korean TTS, cached on disk by (voice, speed, text)."""

import hashlib
import re
import tempfile
from functools import lru_cache
from html import escape
from pathlib import Path

import boto3

from app.config import settings


@lru_cache
def polly():
    return boto3.Session(profile_name=settings.aws_profile, region_name=settings.aws_region).client("polly")


def _voice(voice: str) -> str:
    return settings.polly_voice_b if voice == "b" else settings.polly_voice


def spoken(text: str) -> str:
    """Drop what a reader wouldn't say: stage directions, chat jamo (ㅋㅋ, ㅠㅠ), emoji, and stretched punctuation."""
    text = re.sub(r"\([^)]*\)", " ", text)
    if re.search(r"[가-힣]", text):  # a lone "ㅋㅋㅋ" card still needs something to say
        text = re.sub(r"[ㄱ-ㅎㅏ-ㅣ]{2,}", " ", text)
    text = re.sub(r"[~～\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F]+", " ", text)
    text = re.sub(r"([!?.,])[!?.,]*\1", r"\1", text.replace("…", ". "))
    return re.sub(r"\s+", " ", text).strip() or "음"


def audio_id(text: str, speed: int = 100, voice: str = "a") -> str:
    name = {100: "normal", 75: "slow"}.get(speed, str(speed))
    return hashlib.sha1(f"{_voice(voice)}|{name}|{text}".encode()).hexdigest()


def synthesize(text: str, speed: int = 100, voice: str = "a") -> Path:
    """MP3 of `text` at `speed` percent. Polly sets the pace itself, since stretching audio in the browser distorts it."""
    text = spoken(text)
    path = settings.audio_dir / f"{audio_id(text, speed, voice)}.mp3"
    if path.exists():
        return path
    resp = polly().synthesize_speech(
        Text=f'<speak><prosody rate="{speed}%">{escape(text)}</prosody></speak>',
        TextType="ssml",
        OutputFormat="mp3",
        VoiceId=_voice(voice),
        Engine="neural",
        LanguageCode="ko-KR",
    )
    # Write elsewhere, then rename: a second request must never see a half-written file.
    with tempfile.NamedTemporaryFile(dir=settings.audio_dir, suffix=".part", delete=False) as f:
        f.write(resp["AudioStream"].read())
    Path(f.name).replace(path)
    return path
