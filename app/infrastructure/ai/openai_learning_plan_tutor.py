"""OpenAI implementation of the LearningPlanTutor gateway."""
from __future__ import annotations

import json

from app.infrastructure.ai.openai_client_base import OpenAIClientBase


class OpenAILearningPlanTutor(OpenAIClientBase):
    """Calls OpenAI to generate exercises and evaluate answers for structured learning modules."""

    _EXERCISE_SCHEMA = (
        "Return ONLY a valid JSON object. Schema:\n"
        "{\n"
        '  "criterion_id": "<which criterion this exercise targets>",\n'
        '  "type": "MCQ" | "FILL_BLANK" | "TRANSLATE" | "TRUE_FALSE",\n'
        '  "prompt": "<the exercise prompt shown to the student>",\n'
        '  "options": ["<option A>", "<option B>", ...] | null,\n'
        '  "correct_answer": "<the correct answer string>",\n'
        '  "hint": "<optional short hint>" | null\n'
        "}\n"
    )

    _EVAL_SCHEMA = (
        "Return ONLY a valid JSON object. Schema:\n"
        "{\n"
        '  "passed": true | false,\n'
        '  "feedback": "<brief constructive feedback in English, max 2 sentences>",\n'
        '  "correct_example": "<the ideal correct answer if the student was wrong, or null>"\n'
        "}"
    )


    def generate_exercise(
        self,
        llm_context: str,
        revision_prompt: str | None,
        progress_summary: dict,
        mode: str,
        criterion_ids: list[str] | None = None,
        session_history: list[dict] | None = None,
    ) -> str:
        """Generate a single exercise targeting an unmastered or partially-mastered criterion."""
        # Build compact progress context
        progress_text = ""
        for cid, info in progress_summary.items():
            correct = info.get("correct_count", 0)
            required = info.get("required", 1)
            passed = info.get("passed", False)
            if passed:
                progress_text += f"  ✓ {cid}: PASSED ({correct}/{required} correct)\n"
            else:
                progress_text += f"  ✗ {cid}: {correct}/{required} correct (needs {required - correct} more)\n"

        history_text = ""
        if session_history:
            history_text = "\n\nSESSION HISTORY (What happened so far in this attempt):\n"
            for item in session_history:
                history_text += f"- Criterion: {item.get('criterion_id')}, Question: {item.get('prompt')}, Correct: {item.get('is_correct')}\n"

        mode_instruction = ""
        if mode == "REVISION" and revision_prompt:
            mode_instruction = f"\n\nREVISION MODE CONTEXT:\n{revision_prompt}"

        criterion_constraint = ""
        if criterion_ids:
            criterion_constraint = (
                f"\n\nVALID CRITERION IDs (you MUST use one of these exactly as the criterion_id value): "
                f"{', '.join(criterion_ids)}"
            )

        system = (
            f"{llm_context}{mode_instruction}\n\n"
            f"STUDENT PROGRESS SUMMARY (correct_count/required to pass):\n{progress_text}{history_text}\n\n"
            "Generate ONE exercise targeting a criterion the student has NOT yet passed (passed ✗). "
            "Prioritise the criterion with the fewest correct answers relative to its required count. "
            "If all criteria are passed (revision mode), pick any criterion and make it challenging. "
            "IMPORTANT: Look at the SESSION HISTORY and target sub-parts of the criterion that have "
            "NOT been tested yet (e.g. if numbers 3, 7, 9 were already asked, ask about a different number).\n\n"
            f"{criterion_constraint}\n\n"
            f"{self._EXERCISE_SCHEMA}"
        )

        response = self._call(
            "OpenAILearningPlanTutor.generate_exercise",
            [{"role": "system", "content": system}],
            response_format={"type": "json_object"},
        )
        return (response.choices[0].message.content or "{}").strip()

    def evaluate_answer(
        self,
        criterion_id: str,
        criterion_description: str,
        exercise: str,
        user_answer: str,
        session_history: list[dict] | None = None,
        lesson_content: str | None = None,
    ) -> dict:
        """Evaluate the student's answer. The APPLICATION layer makes the final pass/fail decision."""
        history_text = ""
        if session_history:
            history_text = "\n\nSESSION HISTORY (Recent exercises for this criterion):\n"
            for item in session_history:
                if item.get("criterion_id") == criterion_id:
                    history_text += f"- Question: {item.get('prompt')}, Correct: {item.get('is_correct')}\n"

        lesson_text = ""
        if lesson_content:
            lesson_text = (
                f"\n\nLESSON MATERIAL (what the student was taught for this criterion — "
                f"use this to determine what vocabulary/forms are acceptable):\n"
                f"{lesson_content}\n"
                f"--- END LESSON ---"
            )

        system = (
            f"You are a language teacher evaluating a student's answer.\n"
            f"Criterion being tested: {criterion_description}\n"
            f"Current Exercise: {exercise}\n\n"
            "Evaluate whether the student's answer is CORRECT for this specific exercise. "
            "Be lenient with minor spelling/accent errors; focus on correct grammar and meaning. "
            "Set 'passed': true if the answer is correct or acceptably close, false if it is wrong. "
            "Do NOT factor in how many previous attempts the student has had — only judge this single answer.\n\n"
            f"STUDENT HISTORY FOR THIS CRITERION (for context only):{history_text}"
            f"{lesson_text}\n\n"
            f"{self._EVAL_SCHEMA}"
        )
        user = f"Student's answer: {user_answer}"

        response = self._call(
            "OpenAILearningPlanTutor.evaluate_answer",
            [{"role": "system", "content": system}, {"role": "user", "content": user}],
            response_format={"type": "json_object"},
        )
        try:
            result = json.loads(response.choices[0].message.content or "{}")
        except (json.JSONDecodeError, TypeError):
            result = {}

        return {
            "passed": bool(result.get("passed", False)),
            "feedback": str(result.get("feedback", "")).strip(),
            "correct_example": result.get("correct_example"),
        }

