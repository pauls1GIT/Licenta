"""OpenAI implementation of the LessonGenerator gateway."""
from __future__ import annotations

from app.infrastructure.ai.openai_client_base import OpenAIClientBase


class OpenAILessonGenerator(OpenAIClientBase):
    """Generates a concise, structured markdown lesson for a single module criterion.

    The lesson is generated ONCE per (module, criterion, language) triple and
    persisted to the database.  Subsequent requests are served from the DB.
    """


    def generate_lesson(
        self,
        module_title: str,
        subject: str,
        language: str,
        criterion_id: str,
        criterion_description: str,
    ) -> str:
        """Generate a short, student-facing lesson in markdown.

        The lesson explains the concept targeted by `criterion_description`
        within the context of `module_title` / `subject` for the given language.

        Returns:
            A markdown-formatted string (no JSON wrapping).
        """
        system = (
            f"You are an expert {language.capitalize()} language teacher writing a concise lesson "
            f"for an A1-level student.\n\n"
            f"Module: {module_title}\n"
            f"Module subject: {subject}\n"
            f"Target language: {language.capitalize()}\n"
            f"Criterion being taught: {criterion_description}\n\n"
            "Write a SHORT, clear, student-friendly lesson (200-400 words) in Markdown that:\n"
            "1. Explains the concept directly — no fluff.\n"
            "2. Lists key vocabulary or grammar rules in a simple table or bullet list.\n"
            "3. Gives 3-5 concrete examples with the {language} on the left and an English "
            "translation on the right.\n"
            "4. Ends with one or two memory tips or mnemonics.\n\n"
            "Write ONLY the lesson content in Markdown. Do NOT include a title heading — "
            "the system will add one. Do NOT add JSON wrappers."
        )

        response = self._call(
            "OpenAILessonGenerator.generate_lesson",
            [{"role": "system", "content": system}],
        )
        return (response.choices[0].message.content or "").strip()

