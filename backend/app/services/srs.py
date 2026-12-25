"""SM-2 spaced repetition."""

from datetime import date, timedelta

GRADES = {"again": 0, "hard": 3, "good": 4, "easy": 5}


def schedule(ease: float, interval: int, reps: int, grade: str, today: date | None = None) -> tuple[float, int, int, date]:
    """Return (ease, interval_days, reps, due) after reviewing a card with `grade`."""
    q = GRADES[grade]
    today = today or date.today()
    if q < 3:
        reps, interval = 0, 0  # see it again today
    else:
        reps += 1
        if reps == 1:
            interval = 1
        elif reps == 2:
            interval = 3 if q == 3 else 4 if q == 4 else 6
        else:
            factor = ease * (1.3 if q == 5 else 0.8 if q == 3 else 1.0)
            interval = max(interval + 1, round(interval * factor))
    ease = max(1.3, ease + 0.1 - (5 - q) * (0.08 + (5 - q) * 0.02))
    return ease, interval, reps, today + timedelta(days=interval)
