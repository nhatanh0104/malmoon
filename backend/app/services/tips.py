"""Pronunciation tips from fixed rules. The LLM version stated wrong phonetics (e.g. that plain ㅈ is tense), so no LLM here."""

from app.services.speech import CHO, JONG, Assessment, WordScore, hangul_syllables, jamo

GOOD = 80.0

_PLAIN = "is a plain consonant: relaxed, with only a little air. At the start of a phrase, begin the vowel on a low pitch."
_TENSE = "is tense: tighten your throat and release with no puff of air. Hold your hand to your mouth, and you should feel nothing."
_ASPIRATED = "is aspirated: push out a strong puff of air. You should feel it on your hand."
_SOUNDS = {
    **dict.fromkeys("ㄱㄷㅂㅈ", _PLAIN),
    **dict.fromkeys("ㄲㄸㅃㅉ", _TENSE),
    **dict.fromkeys("ㅋㅌㅍㅊ", _ASPIRATED),
    "ㅆ": "is a tense s: a sharp, tight hiss. The vowel after it starts high and crisp.",
    "ㅅ": "is a soft, airy s. Before ㅣ and y-sounds it moves toward sh.",
    "ㄹ": "between vowels is one quick tap of the tongue. At the end of a syllable, keep the tongue tip up behind your teeth.",
    "ㅎ": "is a light breath, and between vowels it nearly disappears.",
    "ㅓ": "is an open sound: drop your jaw and keep your lips relaxed. If your lips round, it turns into ㅗ.",
    "ㅗ": "needs small, rounded lips pushed forward. If they relax, it turns into ㅓ.",
    "ㅡ": "is made with teeth nearly closed and lips pulled flat, never rounded.",
    "ㅜ": "needs tightly rounded lips. If they go flat, it turns into ㅡ.",
    "ㅕ": "is a quick y gliding into an open ㅓ. Keep your lips relaxed.",
    "ㅛ": "is a quick y gliding into a rounded ㅗ.",
    "ㅢ": "starts flat like ㅡ and slides to ㅣ. As the particle 의, people usually just say 에.",
}
_FINALS = {
    **dict.fromkeys("ㄱㄲㅋ", "Close the back of your throat and stop, without releasing any air."),
    **dict.fromkeys("ㄷㅌㅅㅆㅈㅊ", "It ends as an unreleased t: tongue up, then stop, with no hiss."),
    **dict.fromkeys("ㅂㅍ", "Close your lips and stop, without opening them again."),
    "ㄴ": "Finish with your tongue tip behind your upper teeth.",
    "ㅁ": "Finish with your lips fully closed.",
    "ㅇ": "Finish with ng at the back of your mouth, tongue tip down.",
    "ㄹ": "Finish with your tongue tip held up behind your teeth.",
}


def _links(chars: list[str], i: int) -> bool:
    """A simple final consonant moves onto a following silent ㅇ (먹어 → 머거)."""
    if i + 1 >= len(chars):
        return False
    final = JONG[(ord(chars[i]) - 0xAC00) % 28]
    next_initial = CHO[(ord(chars[i + 1]) - 0xAC00) // 588]
    return next_initial == "ㅇ" and final not in ("", "ㅇ", "ㅎ")


def _syllable_tip(w: WordScore, i: int) -> str:
    chars = hangul_syllables(w.word)
    ch = chars[i]
    parts = jamo(ch)
    if _links(chars, i):
        return f"The final consonant of {ch} slides onto {chars[i + 1]}. Say them as one run, with no gap."
    # Use the weakest sound inside the syllable when Azure scored each one.
    scored = w.phonemes if [p.text for p in w.phonemes] == [j for c in chars for j in jamo(c)] else []
    start = sum(len(jamo(c)) for c in chars[:i])
    order = sorted(range(len(parts)), key=lambda k: scored[start + k].score) if scored else range(len(parts))
    has_final = (ord(ch) - 0xAC00) % 28 != 0
    for k in order:
        if has_final and k == len(parts) - 1:
            if parts[k] in _FINALS:
                return f"Final {parts[k]} in {ch}: {_FINALS[parts[k]][0].lower()}{_FINALS[parts[k]][1:]}"
        elif parts[k] in _SOUNDS:
            return f"{parts[k]} in {ch} {_SOUNDS[parts[k]]}"
    return f"Play {ch} slowly and copy it on its own first."


def feedback(a: Assessment, limit: int = 3) -> str:
    """Up to `limit` tips, weakest syllables first, at most one per word."""
    skipped = [w.word for w in a.words if w.error_type == "Omission"]
    weak = []
    for w in a.words:
        if w.error_type in ("Omission", "Insertion"):
            continue
        chars = hangul_syllables(w.word)
        if chars and [s.text for s in w.syllables] == chars:
            i = min(range(len(chars)), key=lambda k: w.syllables[k].score)
            if w.syllables[i].score < GOOD:
                weak.append((w.syllables[i].score, f"{w.word}: {_syllable_tip(w, i)}"))
        elif w.accuracy < GOOD:
            weak.append((w.accuracy, f"{w.word}: play it slowly, then repeat it syllable by syllable."))
    lines = [f"You skipped {', '.join(skipped)}. Say the whole line, even if it's slower."] if skipped else []
    lines += [tip for _, tip in sorted(weak)]
    if lines:
        return "\n".join(lines[:limit])
    if a.fluency < GOOD:
        return "The sounds are clear. Now smooth it out: say the line in one breath, without gaps between words."
    return "Clear and smooth. Try it once more at full native speed."
