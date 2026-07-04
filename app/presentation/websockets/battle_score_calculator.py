"""BattleScoreCalculator — pure scoring policy for battle rounds.

No I/O, no side-effects.  Mirrors the pattern in domain/policies.py.
"""
from __future__ import annotations

QUESTION_TIME_LIMIT: int = 15        # seconds per question
CORRECT_BASE_POINTS: int = 100
SPEED_BONUS_MAX: int = 50
DIFFICULTY_POINT_MULTIPLIERS: dict[str, float] = {
    "easy": 1.0,
    "medium": 1.25,
    "hard": 1.5,
}


class BattleScoreCalculator:
    """Calculates the points earned for a single battle answer.

    Separated from BattleRuntime so the scoring rules can be tested
    independently and changed without touching orchestration code.
    """

    def calculate_points(
        self,
        *,
        is_correct: bool,
        elapsed: float,
        difficulty: str,
    ) -> int:
        """Return points awarded.  0 if the answer was wrong."""
        if not is_correct:
            return 0
        time_fraction = min(elapsed, QUESTION_TIME_LIMIT) / QUESTION_TIME_LIMIT
        speed_bonus = max(0, int(round(SPEED_BONUS_MAX * (1 - time_fraction))))
        multiplier = DIFFICULTY_POINT_MULTIPLIERS.get(difficulty, 1.0)
        return int(round((CORRECT_BASE_POINTS + speed_bonus) * multiplier))

