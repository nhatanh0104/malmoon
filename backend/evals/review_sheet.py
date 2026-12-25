"""Write evals/review.csv, a sheet for a Korean speaker to check: every test word with its tip, and every tutor test sentence."""

import csv

from app.services import sounds, tips
from evals.tips_eval import HERE, rows, tip_for


def main() -> None:
    with open(HERE / "review.csv", "w", encoding="utf-8-sig", newline="") as f:  # the BOM makes Excel read Hangul correctly
        out = csv.writer(f)
        out.writerow(["종류", "단어/문장", "앱의 답", "앱의 설명", "맞아요? (O/X)", "의견"])
        for word, _, weak, _ in rows("tips.tsv"):
            out.writerow(["발음", word, f"[{sounds.pronounce(word).spoken}]", tip_for(tips, word, int(weak)), "", ""])
        for name in ("tutor_dev.tsv", "tutor_test.tsv"):
            for kind, sentence, fixes in rows(name):
                out.writerow(["문장", sentence, "자연스러운 문장" if kind == "good" else "틀린 문장", fixes.replace("|", " / "), "", ""])
    print(f"Wrote {HERE / 'review.csv'}")


if __name__ == "__main__":
    main()
