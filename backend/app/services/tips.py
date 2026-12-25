"""Pronunciation tips from fixed rules, based on how a word is said (see sounds.py), not how it is spelled.

The LLM version stated wrong phonetics (e.g. that plain ㅈ is tense), so no LLM here."""

from app.services.sounds import Change, Said, pronounce, split
from app.services.speech import JONG, Assessment, WordScore, hangul_syllables, jamo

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
_FINALS = {  # finals as spoken: only these seven exist
    "ㄱ": "close the back of your throat and stop, without releasing any air.",
    "ㄷ": "stop with your tongue behind your upper teeth, with no hiss and no release.",
    "ㅂ": "close your lips and stop, without opening them again.",
    "ㄴ": "finish with your tongue tip behind your upper teeth.",
    "ㅁ": "finish with your lips fully closed.",
    "ㅇ": "finish with ng at the back of your mouth, tongue tip down.",
    "ㄹ": "finish with your tongue tip held up behind your teeth.",
}


def _bare(word: str) -> str:
    return word.strip(".,!?~…\"'()")


def _sentence(note: str) -> str:
    return f"{note[0].upper()}{note[1:]}."


def said_as(word: str, changes: list[Change] | None = None, limit: int = 2) -> str:
    """"학교 is said [학꾜]. After the stopped ㄱ sound, …" or "" when the word sounds as written."""
    s = pronounce(word)
    if s.spoken == s.written:
        return ""
    notes = dict.fromkeys(_sentence(c.note) for c in (s.changes if changes is None else changes))
    return " ".join([f"{_bare(word)} is said [{s.spoken}].", *list(notes)[:limit]])


def _onset_tip(s: Said, i: int, lead: str) -> str:
    ch = s.spoken[i]
    before = JONG[(ord(s.spoken[i - 1]) - 0xAC00) % 28] if i else None
    if lead in "ㄱㄷㅂㅅㅈ" and before in ("ㄴ", "ㅁ", "ㅇ", "ㄹ"):
        # Some compounds tense here and spelling doesn't show it, so don't promise a plain sound for an unlisted word.
        return f"Listen closely to the {lead} in {ch}: after {before} it's soft in most words but tight in some. Copy the native audio."
    if lead in "ㄱㄷㅂㅈ" and i:
        return f"{lead} in {ch} sits between voiced sounds, so it's soft and relaxed, with no puff of air."
    return f"{lead} in {ch} {_SOUNDS[lead]}"


def syllable_tip(word: str, i: int, weakest: list[str] | None = None) -> str:
    """Tip for syllable `i`: the sound change it takes part in, or else how to make its sound.

    `weakest` orders its written sounds ("lead", "vowel", "tail") worst first, when they were scored separately.
    """
    s = pronounce(word)
    lead, vowel, tail = split(s.spoken[i])
    # A silent ㅇ has no score of its own, so a sound that moved there shows up in the vowel.
    silent = split(s.written[i])[0] == "ㅇ"
    touching = {
        "lead": [c for c in s.changes if c.right == i and c.left < i],
        "vowel": [c for c in s.changes if c.left == c.right == i or (silent and c.right == i)],
        "tail": [c for c in s.changes if c.left == i and c.right > i],
    }
    if weakest:
        for part in weakest:
            if touching[part]:
                return said_as(word, touching[part])
            if part == "vowel" and vowel in _SOUNDS:
                return f"{said_as(word, [])} {vowel} in {s.spoken[i]} {_SOUNDS[vowel]}".strip()
            if part == "tail" and tail:
                return f"{said_as(word, [])} Final {tail} in {s.spoken[i]}: {_FINALS[tail]}".strip()
            if part == "lead" and lead in _SOUNDS:
                return f"{said_as(word, [])} {_onset_tip(s, i, lead)}".strip()
    changes = [c for c in s.changes if i in (c.left, c.right)]
    if changes:
        return said_as(word, changes)
    respelled = said_as(word, [])
    if lead in _SOUNDS:
        tip = _onset_tip(s, i, lead)
    elif vowel in _SOUNDS:
        tip = f"{vowel} in {s.spoken[i]} {_SOUNDS[vowel]}"
    elif tail:
        tip = f"Final {tail} in {s.spoken[i]}: {_FINALS[tail]}"
    else:
        tip = f"Play {s.spoken[i]} slowly and copy it on its own first."
    return f"{respelled} {tip}".strip()


def _labelled(word: str, tip: str) -> str:
    return tip if tip.startswith(_bare(word)) else f"{_bare(word)}: {tip}"


def _weakest_parts(w: WordScore, i: int) -> list[str] | None:
    """The written sounds of syllable `i`, worst score first, when Azure scored each one."""
    chars = hangul_syllables(w.word)
    if [p.text for p in w.phonemes] != [j for c in chars for j in jamo(c)]:
        return None
    lead, _, tail = split(chars[i])
    names = [n for n, there in (("lead", lead != "ㅇ"), ("vowel", True), ("tail", tail)) if there]
    start = sum(len(jamo(c)) for c in chars[:i])
    return [n for _, n in sorted(zip((p.score for p in w.phonemes[start : start + len(names)]), names), key=lambda x: x[0])]


def drill_guide(weak: list[dict]) -> str:
    """How to make the learner's weak sounds, for the top of a drill. `weak` comes from stats.weak_units."""
    guides = []
    for w in weak:
        word = next((x for x in w["words"] if w["unit"] in x and hangul_syllables(x)), "")
        if word and w["kind"] == "syllable":
            guides.append(_labelled(word, syllable_tip(word, hangul_syllables(word).index(w["unit"]))))
        elif w["unit"] in _SOUNDS:
            guides.append(f"{w['unit']} {_SOUNDS[w['unit']]}")
        elif tip := said_as(w["unit"]):
            guides.append(tip)
    return "\n".join(list(dict.fromkeys(guides))[:3])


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
                weak.append((w.syllables[i].score, _labelled(w.word, syllable_tip(w.word, i, _weakest_parts(w, i)))))
        elif w.accuracy < GOOD:
            weak.append((w.accuracy, f"{said_as(w.word) or _bare(w.word)} Play it slowly, then repeat it syllable by syllable."))
    lines = [f"You skipped {', '.join(skipped)}. Say the whole line, even if it's slower."] if skipped else []
    lines += [tip for _, tip in sorted(weak)]
    if lines:
        return "\n".join(lines[:limit])
    if a.fluency < GOOD:
        return "The sounds are clear. Now smooth it out: say the line in one breath, without gaps between words."
    return "Clear and smooth. Try it once more at full native speed."
