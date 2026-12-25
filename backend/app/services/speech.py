"""Azure Speech (optional): Korean pronunciation assessment by syllable. Speech-to-text lives in transcribe.py.

Input audio is 16 kHz mono 16-bit PCM WAV (the frontend encodes it).
"""

import json
import tempfile
from dataclasses import dataclass, field

import azure.cognitiveservices.speech as speechsdk

from app.config import settings

LANG = "ko-KR"
WEAK = 60.0  # below this accuracy a unit is logged as a mistake


class SpeechError(RuntimeError):
    pass


class AzureUnavailable(SpeechError):
    """Azure isn't set up (no key, or a rejected one), so fall back to match.py."""


@dataclass
class Unit:
    text: str
    score: float


@dataclass
class WordScore:
    word: str
    accuracy: float
    error_type: str  # None | Mispronunciation | Omission | Insertion | ...
    syllables: list[Unit] = field(default_factory=list)
    phonemes: list[Unit] = field(default_factory=list)


@dataclass
class Assessment:
    recognized_text: str
    accuracy: float
    fluency: float
    completeness: float
    pron_score: float
    words: list[WordScore]


def _config() -> speechsdk.SpeechConfig:
    if not settings.azure_speech_key:
        raise AzureUnavailable("AZURE_SPEECH_KEY is not set in backend/.env")
    cfg = speechsdk.SpeechConfig(subscription=settings.azure_speech_key, region=settings.azure_speech_region)
    cfg.speech_recognition_language = LANG
    return cfg


def _recognize(wav: bytes, pron: speechsdk.PronunciationAssessmentConfig) -> speechsdk.SpeechRecognitionResult:
    with tempfile.NamedTemporaryFile(suffix=".wav") as f:
        f.write(wav)
        f.flush()
        recognizer = speechsdk.SpeechRecognizer(
            speech_config=_config(), audio_config=speechsdk.audio.AudioConfig(filename=f.name)
        )
        pron.apply_to(recognizer)
        result = recognizer.recognize_once()
    if result.reason == speechsdk.ResultReason.Canceled:
        details = result.cancellation_details
        if "401" in (details.error_details or ""):
            raise AzureUnavailable(
                "Azure rejected the speech key (401). AZURE_SPEECH_KEY and AZURE_SPEECH_REGION must belong to the same Speech resource."
            )
        raise SpeechError(f"Azure canceled: {details.reason} {details.error_details}")
    return result


def assess(wav: bytes, reference_text: str) -> Assessment:
    pron = speechsdk.PronunciationAssessmentConfig(
        reference_text=reference_text,
        grading_system=speechsdk.PronunciationAssessmentGradingSystem.HundredMark,
        granularity=speechsdk.PronunciationAssessmentGranularity.Phoneme,
        enable_miscue=True,
    )
    result = _recognize(wav, pron)
    if result.reason != speechsdk.ResultReason.RecognizedSpeech:
        raise SpeechError("No speech recognized — check your mic and try again.")
    raw = json.loads(result.properties.get(speechsdk.PropertyId.SpeechServiceResponse_JsonResult))
    return parse_assessment(raw)


CHO = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ"
JUNG = "ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ"
JONG = ["", *"ㄱㄲㄳㄴㄵㄶㄷㄹㄺㄻㄼㄽㄾㄿㅀㅁㅂㅄㅅㅆㅇㅈㅊㅋㅌㅍㅎ"]


def hangul_syllables(word: str) -> list[str]:
    return [ch for ch in word if 0xAC00 <= ord(ch) <= 0xD7A3]


def jamo(syllable: str) -> list[str]:
    """Spoken jamo of one Hangul syllable (silent initial ㅇ dropped), matching how Azure counts phonemes."""
    c = ord(syllable) - 0xAC00
    lead, vowel, tail = CHO[c // 588], JUNG[(c % 588) // 28], JONG[c % 28]
    return [j for j in (lead if lead != "ㅇ" else "", vowel, tail) if j]


def _score(entry: dict) -> float:
    return float(entry.get("PronunciationAssessment", {}).get("AccuracyScore", 0))


def _label_units(word: str, syl_entries: list[dict], ph_entries: list[dict]) -> tuple[list[Unit], list[Unit]]:
    """Azure's ko-KR results carry scores but empty labels; recover labels from the Hangul when counts line up."""
    chars = hangul_syllables(word)
    phonemes = [Unit(p.get("Phoneme", ""), _score(p)) for p in ph_entries]
    spoken = [jamo(ch) for ch in chars]
    if len(phonemes) == sum(map(len, spoken)):
        flat = [j for js in spoken for j in js]
        phonemes = [Unit(p.text or flat[i], p.score) for i, p in enumerate(phonemes)]

    syllables = [Unit(s.get("Grapheme") or s.get("Syllable", ""), _score(s)) for s in syl_entries]
    if syllables and len(syllables) == len(chars):
        syllables = [Unit(u.text or chars[i], u.score) for i, u in enumerate(syllables)]
    elif not syllables and phonemes and all(p.text for p in phonemes) and len(phonemes) == sum(map(len, spoken)):
        # Rebuild syllables from phonemes: each syllable scores as the average of its sounds.
        i = 0
        for ch, js in zip(chars, spoken):
            part = phonemes[i : i + len(js)]
            syllables.append(Unit(ch, sum(p.score for p in part) / len(part)))
            i += len(js)
    syllables = [u for u in syllables if u.text]
    return syllables, [p for p in phonemes if p.text]


def parse_assessment(raw: dict) -> Assessment:
    """Turn Azure's detailed JSON into our compact structure (pure, unit-tested)."""
    best = raw["NBest"][0]
    overall = best.get("PronunciationAssessment", best)
    words = []
    for w in best.get("Words", []):
        pa = w.get("PronunciationAssessment", {})
        syllables, phonemes = _label_units(w["Word"], w.get("Syllables", []), w.get("Phonemes", []))
        words.append(
            WordScore(
                word=w["Word"],
                accuracy=float(pa.get("AccuracyScore", 0)),
                error_type=pa.get("ErrorType", "None"),
                syllables=syllables,
                phonemes=phonemes,
            )
        )
    return Assessment(
        recognized_text=raw.get("DisplayText", ""),
        accuracy=float(overall.get("AccuracyScore", 0)),
        fluency=float(overall.get("FluencyScore", 0)),
        completeness=float(overall.get("CompletenessScore", 0)),
        pron_score=float(overall.get("PronScore", 0)),
        words=words,
    )


def weak_units(a: Assessment) -> list[dict]:
    """Mistake rows: omitted/inserted words, plus weak syllables (or phonemes if no syllables)."""
    out = []
    for w in a.words:
        if w.error_type in ("Omission", "Insertion"):
            out.append(dict(word=w.word, unit=w.word, unit_kind="word", error_type=w.error_type, score=w.accuracy))
            continue
        units, kind = (w.syllables, "syllable") if w.syllables else (w.phonemes, "phoneme")
        weak = [u for u in units if u.score < WEAK]
        for u in weak:
            err = w.error_type if w.error_type not in ("None", "") else "LowScore"
            out.append(dict(word=w.word, unit=u.text, unit_kind=kind, error_type=err, score=u.score))
        if not weak and (w.error_type == "Mispronunciation" or w.accuracy < WEAK):
            out.append(dict(word=w.word, unit=w.word, unit_kind="word", error_type=w.error_type, score=w.accuracy))
    return out
