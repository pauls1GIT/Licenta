from __future__ import annotations

from typing import Protocol


class AnswerGrader(Protocol):
    def check(self, given: str, expected: str, question_type: str) -> bool: ...


class LanguageTutor(Protocol):
    def practice(self, language: str, topic: str) -> str: ...
    def challenge(self, language: str, topic: str, difficulty: str = "medium") -> dict: ...
    def battle_questions(self, language: str, topic: str, difficulty: str, count: int) -> list[dict]: ...
    def story_start(self, language: str) -> str: ...
    def story_reply(self, language: str, history: str, user_input: str) -> str: ...
    def sentence_analyze(self, language: str, text: str) -> str: ...
    def learn_generate(self, language: str, category: str, scenario: str | None, difficulty: str, topic_focus: str | None) -> str: ...


class RealtimeClient(Protocol):
    def connect(self, browser_sdp: str, instructions: str, voice: str) -> str: ...


class LearningPlanTutor(Protocol):
    """Gateway for LLM-driven exercise generation within a structured learning module."""

    def generate_exercise(
        self,
        llm_context: str,
        revision_prompt: str | None,
        progress_summary: dict,
        mode: str,
        criterion_ids: list[str] | None = None,
        session_history: list[dict] | None = None,
    ) -> str:
        """Return a JSON string representing a generated exercise.

        Args:
            llm_context:     The module's base instructional context.
            revision_prompt: The module's revision-mode prompt (used when mode='REVISION').
            progress_summary: Compact dict: {criterion_id: {passed, attempts}} — NOT raw telemetry.
            mode:            'LEARN' | 'REVISION'
        """
        ...

    def evaluate_answer(
        self,
        criterion_id: str,
        criterion_description: str,
        exercise: str,
        user_answer: str,
        session_history: list[dict] | None = None,
        lesson_content: str | None = None,
    ) -> dict:
        """Evaluate a user's answer against a criterion.

        Args:
            lesson_content: The pre-generated lesson for this criterion.  When
                provided the evaluator knows exactly what vocabulary and rules
                were taught, so it can grade accordingly.

        Returns a dict with at minimum: {'passed': bool, 'feedback': str}.
        The application layer makes the final decision, but uses this evaluation as input.
        """
        ...


class LessonGenerator(Protocol):
    """Gateway for LLM-driven criterion lesson generation.

    Lessons are generated once per (module, criterion, language) triple and
    cached in the database.  The LLM is told to assume the student has read and
    understood the lesson when generating exercises.
    """

    def generate_lesson(
        self,
        module_title: str,
        subject: str,
        language: str,
        criterion_id: str,
        criterion_description: str,
    ) -> str:
        """Generate a markdown-formatted lesson explaining how to master one criterion.

        Returns plain markdown text (not JSON).
        """
        ...


