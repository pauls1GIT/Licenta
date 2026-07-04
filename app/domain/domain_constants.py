from __future__ import annotations

from unittest.mock import DEFAULT

ALLOWED_LANGUAGES: set[str] = {"romanian", "dutch", "german"}
TOPICS: set[str] = {"grammar", "pronouns", "nouns"}
DIFFICULTIES: set[str] = {"easy", "medium", "hard"}
LESSON_CATEGORIES: set[str] = {"GENERAL_NOTIONS", "REAL_SCENARIOS"}
#DEFAULT_MODEL: str = "deepseek-v4-pro"
#DEFAULT_MODEL: str = "deepseek-v4-flash"
DEFAULT_MODEL: str = "gpt-5.5"

XP_RULES: dict[str, int] = {
    "LEARN_PASS": 20,
    "CHALLENGE_CORRECT": 10,
    "REVIEW_CORRECT": 4,
    "FRIEND_ACCEPTED": 5,
    "BATTLE_WIN": 15,
    "BATTLE_PLAYED": 5,
    # Learning plan
    "MODULE_CRITERION_PASSED": 8,   # per criterion first-pass
    "MODULE_COMPLETED": 30,          # completing all criteria in a module
    "MODULE_REVISION_COMPLETED": 10, # finishing a revision attempt
}

PERFECT_LEARN_BONUS = 10
FIRST_TRY_LEARN_BONUS = 5
FIRST_TRY_CHALLENGE_BONUS = 3
MODULE_ALL_FIRST_TRY_BONUS = 15  # all criteria passed on first attempt each
MODULE_PERFECT_REVISION_BONUS = 5  # all criteria passed in a revision session

GENERAL_NOTION_THEMES: list[str] = [
    "subject_pronouns",
    "possessive_pronouns",
    "articles",
    "plural_nouns",
    "present_tense",
    "past_tense",
    "future_constructions",
    "negation",
    "question_forms",
    "word_order",
    "adjective_agreement",
]

SCENARIO_THEMES: dict[str, list[str]] = {
    "hotel": ["check_in", "breakfast", "wifi_request", "room_problem", "checkout", "reservation_change"],
    "restaurant": ["ordering_food", "asking_for_menu", "allergy_request", "reservation", "paying_bill", "complaint"],
}

MASTERY_ALPHA = 0.35
