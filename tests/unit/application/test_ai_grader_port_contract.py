from dataclasses import dataclass
from typing import Protocol

import pytest

pytestmark = pytest.mark.unit


@dataclass(frozen=True)
class GradePrompt:
    question: str
    expected_answer: str
    user_answer: str


@dataclass(frozen=True)
class GradeResult:
    is_correct: bool
    feedback: str


class AnswerGrader(Protocol):
    def grade(self, prompt: GradePrompt) -> GradeResult: ...


class FakeAnswerGrader:
    def grade(self, prompt: GradePrompt) -> GradeResult:
        is_correct = prompt.user_answer.strip().lower() == prompt.expected_answer.strip().lower()
        return GradeResult(is_correct=is_correct, feedback="ok" if is_correct else "try again")


def test_answer_grader_contract_correct_answer():
    grader: AnswerGrader = FakeAnswerGrader()

    result = grader.grade(
        GradePrompt(
            question="Translate 'hello' to French",
            expected_answer="bonjour",
            user_answer="Bonjour",
        )
    )

    assert result.is_correct is True
    assert result.feedback == "ok"


def test_answer_grader_contract_wrong_answer():
    grader: AnswerGrader = FakeAnswerGrader()

    result = grader.grade(
        GradePrompt(
            question="Translate 'hello' to French",
            expected_answer="bonjour",
            user_answer="hola",
        )
    )

    assert result.is_correct is False
