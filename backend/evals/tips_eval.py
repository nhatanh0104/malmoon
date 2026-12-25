"""Score the pronunciation tips on evals/tips.tsv and the sound rules on the other lists. No cloud calls.

    uv run python -m evals.tips_eval            # current code
    uv run python -m evals.tips_eval --old REV  # tips.py as of a git revision, for the before/after comparison

A tip passes when it names the word's sound change and gives the right pronunciation. Tips from before sounds.py never wrote
a pronunciation, so those only need to name the change, on either syllable, which is the easier test. Plain words pass if no change is claimed.
"""

import subprocess
import sys
from pathlib import Path
from types import ModuleType

from app.services import sounds, speech, tips

HERE = Path(__file__).parent


def rows(name: str) -> list[list[str]]:
    return [line.split("\t") for line in (HERE / name).read_text().splitlines()]


def tip_for(module, word: str, weak: int) -> str:
    units = [speech.Unit(c, 40 if i == weak else 95) for i, c in enumerate(speech.hangul_syllables(word))]
    scored = speech.WordScore(word, 60, "None", units, [])
    return module.feedback(speech.Assessment(word, 60, 90, 100, 60, [scored]))


def passes(tip: str, word: str, said: str, kind: str, old: bool) -> bool:
    claims = "slides onto" in tip or "is said [" in tip
    if kind == "plain":
        return not claims
    if old:
        return kind == "link" and "slides onto" in tip
    return f"[{said}]" in tip


def main() -> None:
    old = "--old" in sys.argv
    module = tips
    if old:
        rev = sys.argv[sys.argv.index("--old") + 1]
        source = subprocess.run(["git", "show", f"{rev}:./app/services/tips.py"], capture_output=True, text=True, check=True).stdout
        module = ModuleType("old_tips")
        exec(source, module.__dict__)
    totals: dict[str, list[int]] = {}
    for word, said, weak, kind in rows("tips.tsv"):
        tip = tip_for(module, word, int(weak))
        ok = passes(tip, word, said, kind, old)
        if old and not ok and kind != "plain" and int(weak):  # its linking tip hung on the first of the two syllables
            ok = passes(tip_for(module, word, int(weak) - 1), word, said, kind, old)
        got = totals.setdefault(kind, [0, 0])
        got[0] += ok
        got[1] += 1
        if not ok or "-v" in sys.argv:
            print(f"{'ok  ' if ok else 'MISS'} {word} [{said}]  {tip}")
    changed = [v for k, v in totals.items() if k != "plain"]
    print("\nTips:", ", ".join(f"{k} {a}/{b}" for k, (a, b) in totals.items()))
    print(f"Words with a sound change: {sum(a for a, _ in changed)}/{sum(b for _, b in changed)}")
    if old:
        return
    for name in ("official.tsv", "everyday.tsv"):
        data = rows(name)
        miss = [f"{r[-2]} [{sounds.pronounce(r[-2]).spoken}], listed as [{r[-1]}]" for r in data if sounds.pronounce(r[-2]).spoken not in r[-1].split("/")]
        listed = sum(bool(sounds._LEXICON_RE.search(r[-2])) for r in data)
        print(f"\n{name}: {len(data) - len(miss)}/{len(data)} ({listed} use the word list)\n  " + "\n  ".join(miss))


if __name__ == "__main__":
    main()
