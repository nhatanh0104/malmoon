"""How often the tutor corrects a good sentence, and how often it misses a mistake. Makes 40 or more billable Bedrock calls per run.

    uv run python -m evals.tutor_eval dev|test [runs] [--old]

The prompt was tuned on tutor_dev.tsv only; tutor_test.tsv is for the reported score. --old checks with the original
single prompt (evals/old_tutor.py) for comparison. Each file lists good sentences, and bad ones with the forms (separated by |) of which a right correction contains at least one.
"""

import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from botocore.exceptions import ClientError

from app.config import settings
from app.services import tutor
from app.services.llm import LLMError
from evals import old_tutor

OPENING = [{"role": "user", "content": "(시작)"}, {"role": "assistant", "content": "안녕하세요! 오늘은 무슨 얘기를 해 볼까요?"}]


def squash(text: str) -> str:
    return re.sub(r"[\s.,!?~]", "", text)


def judge(row: tuple[str, str, str]) -> tuple[str, str, str]:
    for wait in (3, 6, 12, 0):
        try:
            return _judge(row)
        except LLMError:
            return "error shown to the learner", row[1], ""
        except ClientError as e:
            if e.response["Error"]["Code"] != "ThrottlingException" or not wait:
                raise
            time.sleep(wait)
    raise AssertionError


def _judge(row: tuple[str, str, str]) -> tuple[str, str, str]:
    kind, said, wanted = row
    if "--old" in sys.argv:
        correction, corrected = old_tutor.check(OPENING, said)
    else:
        correction, corrected = tutor.check(said, OPENING[-1]["content"])
    if kind == "good":
        verdict = "corrected a good sentence" if correction else "ok"
    elif not correction:
        verdict = "missed"
    else:
        fixed = squash(corrected or correction)
        verdict = "ok" if any(squash(w) in fixed for w in wanted.split("|")) else "wrong fix"
    return verdict, said, f"{corrected} | {correction}"


def main() -> None:
    runs = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 1
    rows = [tuple(line.split("\t")) for line in (Path(__file__).parent / f"tutor_{sys.argv[1]}.tsv").read_text().splitlines()] * runs
    with ThreadPoolExecutor(3) as pool:
        results = list(pool.map(judge, rows))
    print(f"Model {settings.model_smart}, {runs} run(s)")
    for (kind, *_), (verdict, said, fix) in zip(rows, results):
        if verdict != "ok":
            print(f"{verdict}: {said}\n    → {fix}")
    for kind in ("good", "bad"):
        got = [v for (k, *_), (v, *_) in zip(rows, results) if k == kind]
        print(kind, {v: got.count(v) for v in dict.fromkeys(got)}, "of", len(got))


if __name__ == "__main__":
    main()
