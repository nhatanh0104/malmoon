"""Scoring without Azure: which words of the line did speech recognition understand?

This measures whether you'd be understood, not how each sound was pronounced, so it never produces syllable scores.
"""

from difflib import SequenceMatcher

from app.services.speech import Assessment, WordScore, hangul_syllables
from app.services.tips import said_as

# Vowels that sound the same in today's Seoul speech, so spelling differences between them aren't mistakes.
_SAME = {1: 5, 3: 7, 10: 15, 11: 15}  # ㅐ=ㅔ, ㅒ=ㅖ, ㅙ=ㅞ, ㅚ=ㅞ (indexes into the 21 vowels)


def _key(syllable: str) -> int:
    code = ord(syllable) - 0xAC00
    vowel = (code % 588) // 28
    return code + (_SAME.get(vowel, vowel) - vowel) * 28


def compare(reference: str, heard: str) -> Assessment:
    """Align by syllable, ignoring spacing. A word's accuracy is the share of its syllables that came through."""
    words = [w for w in reference.split() if hangul_syllables(w)]
    ref = [_key(s) for w in words for s in hangul_syllables(w)]
    got = [_key(s) for s in hangul_syllables(heard)]
    hit = [False] * len(ref)
    for block in SequenceMatcher(None, ref, got, autojunk=False).get_matching_blocks():
        for i in range(block.a, block.a + block.size):
            hit[i] = True
    scored, at = [], 0
    for w in words:
        n = len(hangul_syllables(w))
        share = 100 * sum(hit[at : at + n]) / n
        scored.append(WordScore(word=w, accuracy=share, error_type="None" if share == 100 else "Unclear"))
        at += n
    overall = 100 * sum(hit) / len(hit) if hit else 0.0
    return Assessment(recognized_text=heard, accuracy=overall, fluency=0, completeness=overall, pron_score=overall, words=scored)


def feedback(a: Assessment) -> str:
    missed = [w.word for w in sorted(a.words, key=lambda w: w.accuracy) if w.accuracy < 100]
    if not missed:
        return "Every word came through. Now try it at full native speed."
    names = ", ".join(w.strip(".,!?~…\"'") for w in missed[:3])
    # Reading a word as it's spelled is a common reason it isn't understood.
    sounds = [tip for w in missed[:3] if (tip := said_as(w))][:2]
    return "\n".join([f"Not caught clearly: {names}. Play the line slowly, repeat just that part, then say the whole line again.", *sounds])
