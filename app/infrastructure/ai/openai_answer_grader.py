from __future__ import annotations

import json
import logging

from app.domain.domain_policies import normalize_text
from app.infrastructure.ai.openai_client_base import OpenAIClientBase

logger = logging.getLogger(__name__)


class OpenAIAnswerGrader(OpenAIClientBase):

    def _llm_translation_acceptable(self, given: str, expected: str) -> bool:
        try:
            messages = [
                {
                    "role": "system",
                    "content": (
                        "You are a strict but fair language-exam grader. Reply ONLY with JSON: {\"accepted\": true|false}. "
                        "Accept if the student's answer conveys the same meaning, allowing synonyms, minor typos, and small grammar variation."
                    ),
                },
                {"role": "user", "content": f"EXPECTED: {expected}\nSTUDENT: {given}"},
            ]
            response = self._call(
                "OpenAIAnswerGrader._llm_translation_acceptable",
                messages,
                response_format={"type": "json_object"},
                temperature=0,
            )
            data = json.loads(response.choices[0].message.content or "{}")
            return bool(data.get("accepted", False))
        except Exception as exc:
            logger.warning("LLM answer grading failed, falling back to string match: %s", exc)
            expected_n = normalize_text(expected)
            given_n = normalize_text(given)
            return bool(expected_n and given_n and (expected_n in given_n or given_n in expected_n))

    def check(self, given: str, expected: str, question_type: str) -> bool:
        q_type = (question_type or "").upper().strip()
        given_n = normalize_text(given)
        expected_n = normalize_text(expected)
        if q_type == "TRUE_FALSE":
            return given_n == expected_n
        if q_type == "MCQ":
            return given_n == expected_n
        if q_type in {"TRANSLATE", "FREE_TEXT"}:
            if given_n == expected_n:
                return True
            return self._llm_translation_acceptable(given, expected)
        return given_n == expected_n
