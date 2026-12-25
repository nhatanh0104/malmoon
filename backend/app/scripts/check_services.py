"""Smoke-test every cloud dependency: `uv run python -m app.scripts.check_services`."""

import io
import time
import wave

from app.config import settings
from app.services import llm, match, speech, transcribe, tts

SENTENCE = "안녕하세요. 저는 한국어를 공부하고 있어요."


def check(name, fn):
    try:
        print(f"[ok]   {name}: {fn()}")
    except Exception as e:  # noqa: BLE001
        print(f"[FAIL] {name}: {type(e).__name__}: {e}")


def bedrock(model):
    def run():
        return llm.ask([{"role": "user", "content": "Say 안녕 and nothing else."}], "Be brief.", tier=model, max_tokens=200)
    return run


def polly():
    return f"{tts.synthesize(SENTENCE).stat().st_size} bytes mp3"


def spoken() -> bytes:
    """Polly reading the test sentence, as the 16 kHz WAV the app records."""
    pcm = tts.polly().synthesize_speech(
        Text=SENTENCE, OutputFormat="pcm", SampleRate="16000", VoiceId=settings.polly_voice, Engine="neural", LanguageCode="ko-KR"
    )["AudioStream"].read()
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(pcm)
    return buf.getvalue()


def stt():
    began = time.monotonic()
    heard = transcribe.transcribe(spoken())
    return f"heard {heard!r} ({match.compare(SENTENCE, heard).accuracy:.0f}% match, {time.monotonic() - began:.1f} s)"


def azure():
    a = speech.assess(spoken(), SENTENCE)
    return f"pron {a.pron_score:.0f}, accuracy {a.accuracy:.0f}, words {[w.word for w in a.words]}"


if __name__ == "__main__":
    print(f"region={settings.aws_region} fast={settings.model_fast} smart={settings.model_smart}")
    check("Bedrock fast", bedrock("fast"))
    check("Bedrock smart", bedrock("smart"))
    check("Polly", polly)
    check("Transcribe", stt)
    if settings.azure_speech_key:
        check("Azure syllable scoring (optional)", azure)
    else:
        print("[skip] Azure syllable scoring (optional): no key set")
