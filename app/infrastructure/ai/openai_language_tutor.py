from __future__ import annotations

import json
import uuid

from app.domain.domain_policies import ensure_difficulty, ensure_language, ensure_topic
from app.infrastructure.ai.openai_client_base import OpenAIClientBase


class OpenAILanguageTutor(OpenAIClientBase):

    def practice(self, language: str, topic: str) -> str:
        language = ensure_language(language)
        topic = ensure_topic(topic)
        message = f"Teach {topic} in {language}. Be concise. Provide 6 examples. No quizzes."
        response = self._call("OpenAILanguageTutor.practice", [{"role": "user", "content": message}])
        return (response.choices[0].message.content or "").strip()

    def challenge(self, language: str, topic: str, difficulty: str = "medium") -> dict:
        language = ensure_language(language)
        topic = ensure_topic(topic)
        difficulty = ensure_difficulty(difficulty)
        system = (
            f"Generate a challenge based on this unique ID: {uuid.uuid4()}\n"
            "You are a language teacher creating exercises. "
            "Return ONLY a valid JSON object — no markdown, no extra text.\n"
            "Schema:\n"
            "{\n"
            '  "type": "TRUE_FALSE" | "TRANSLATE",\n'
            '  "prompt": "<the question or sentence to translate>",\n'
            '  "answer": "<correct answer as a string>"\n'
            "}\n"
            "Rules:\n"
            "- Adjust complexity to the requested difficulty. easy = simple vocabulary and short sentences; medium = balanced; hard = more nuanced grammar or longer translation.\n"
            "- TRUE_FALSE: prompt is a statement about the language; answer must be exactly 'true' or 'false'.\n"
            "- TRANSLATE: prompt is a sentence in the target language; answer is the English translation."
        )
        user = f"Language: {language}\nTopic: {topic}\nDifficulty: {difficulty}\nGenerate one challenge."
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        response = self._call("OpenAILanguageTutor.challenge", messages, response_format={"type": "json_object"})
        data = json.loads(response.choices[0].message.content or "{}")
        q_type = str(data.get("type", "TRANSLATE")).upper().strip()
        if q_type not in {"TRUE_FALSE", "TRANSLATE"}:
            q_type = "TRANSLATE"
        return {
            "type": q_type,
            "prompt": str(data.get("prompt", "")).strip(),
            "answer": str(data.get("answer", "")).strip(),
            "difficulty": difficulty,
        }

    def story_start(self, language: str) -> str:
        language = ensure_language(language)
        message = f"Start a hotel receptionist conversation in {language}. Keep it short. Ask the guest a question."
        response = self._call("OpenAILanguageTutor.story_start", [{"role": "user", "content": message}])
        return (response.choices[0].message.content or "").strip()

    def story_reply(self, language: str, history: str, user_input: str) -> str:
        language = ensure_language(language)
        message = (
            f"You are a hotel receptionist speaking {language}. Continue the conversation. Keep it short. Ask one follow-up question.\n\n"
            f"Conversation so far:\n{history}\n\nUser: {user_input}"
        )
        response = self._call("OpenAILanguageTutor.story_reply", [{"role": "user", "content": message}])
        return (response.choices[0].message.content or "").strip()

    def sentence_analyze(self, language: str, text: str) -> str:
        language = ensure_language(language)
        system = f"""
You are an expert computational linguist and structured JSON generator.
Analyze exactly one sentence in {language} and return exactly one JSON object.
Do not use markdown.
Schema:
{{
  "sentence": "Original sentence here.",
  "romanization": "IPA / pronunciation / romanization.",
  "tokens": [{{"id": 0, "word": "surface", "lemma": "dictionary", "tr": "English gloss", "pos": "Noun", "col": "noun"}}],
  "phrases": [{{"id": "np1", "label": "Noun Phrase", "tids": [0], "level": 0}}]
}}
Rules:
- Token IDs must be zero-based and contiguous.
- Punctuation must be separate tokens with col="punctuation".
- col must be one of: noun, verb, adjective, adverb, determiner, preposition, pronoun, punctuation.
- Phrase labels must be one of: Noun Phrase, Subj. Phrase, Verb Phrase, Prep. Phrase, Sentence.
- Every phrase tid must reference an existing token.
- sentence must match the user input exactly.
"""
        messages = [{"role": "system", "content": system}, {"role": "user", "content": f"Analyze this sentence: {text}"}]
        response = self._call("OpenAILanguageTutor.sentence_analyze", messages, response_format={"type": "json_object"})
        return response.choices[0].message.content or "{}"

    def learn_generate(self, language: str, category: str, scenario: str | None, difficulty: str = "medium", topic_focus: str | None = None) -> str:
        language = ensure_language(language)
        difficulty = ensure_difficulty(difficulty)
        category = category.strip().upper()
        if category not in {"GENERAL_NOTIONS", "REAL_SCENARIOS"}:
            raise ValueError("Invalid category")
        if category == "REAL_SCENARIOS" and (not scenario or not scenario.strip()):
            raise ValueError("Scenario required")
        system = (
            "Return ONLY a JSON object. "
            "JSON schema:\n"
            "{\n"
            '  "language": string,\n'
            '  "category": "GENERAL_NOTIONS"|"REAL_SCENARIOS",\n'
            '  "scenario": string|null,\n'
            '  "text_target": string,\n'
            '  "translation_en": string,\n'
            '  "explanations": {"grammar_notes": [string], "vocabulary": [{"term": string, "meaning_en": string, "notes": string|null}], "patterns": [{"pattern": string, "meaning_en": string, "example": string}]},\n'
            '  "questions": [{"type": "MCQ"|"TRUE_FALSE"|"FREE_TEXT", "question": string, "options": [string]|null, "answer": string|boolean, "explanation": string}]\n'
            "}\n"
            "Rules: produce exactly 10 questions. Difficulty must influence sentence length, grammar variety, and question complexity. The lesson must follow topic_focus when provided."
        )
        if category == "GENERAL_NOTIONS":
            user = (
                f"Language: {language}\nCategory: GENERAL_NOTIONS\nDifficulty: {difficulty}\nTopic focus: {topic_focus or 'fresh_general_focus'}\n"
                "Write a ~100-word text teaching this focus. Then translation, structured explanations, and 10 questions."
            )
        else:
            user = (
                f"Language: {language}\nCategory: REAL_SCENARIOS\nScenario: {scenario}\nDifficulty: {difficulty}\nMicro-situation focus: {topic_focus or 'fresh_micro_situation'}\n"
                "Write a ~100-word text for this real scenario and micro-situation. Then translation, structured explanations, and 10 questions."
            )
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        response = self._call("OpenAILanguageTutor.learn_generate", messages, response_format={"type": "json_object"})
        return (response.choices[0].message.content or "{}").strip()

    def battle_questions(self, language: str, topic: str, difficulty: str, n: int) -> list[dict]:
        language = ensure_language(language)
        topic = ensure_topic(topic)
        difficulty = ensure_difficulty(difficulty)
        system = (
            f"You are a language teacher creating a real-time quiz. Generate exactly {n} quiz questions.\n"
            "Return ONLY a valid JSON object. Schema: {\"questions\": [{\"type\": \"TRUE_FALSE\"|\"TRANSLATE\", \"prompt\": string, \"answer\": string}]}\n"
            f"Difficulty: {difficulty}. Aim for a roughly 50/50 mix. Unique seed: {uuid.uuid4()}"
        )
        user = f"Language: {language}\nTopic: {topic}\nDifficulty: {difficulty}\nGenerate {n} questions now."
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        response = self._call("OpenAILanguageTutor.battle_questions", messages, response_format={"type": "json_object"})
        data = json.loads(response.choices[0].message.content or "{}")
        questions = data.get("questions", [])
        if not isinstance(questions, list):
            raise ValueError("Invalid battle question payload")
        cleaned: list[dict] = []
        for raw in questions[:n]:
            q_type = str(raw.get("type", "TRANSLATE")).upper().strip()
            if q_type not in {"TRUE_FALSE", "TRANSLATE"}:
                q_type = "TRANSLATE"
            answer = str(raw.get("answer", "")).strip()
            if q_type == "TRUE_FALSE":
                answer = "true" if answer.lower() == "true" else "false"
            cleaned.append({"type": q_type, "prompt": str(raw.get("prompt", "")).strip(), "answer": answer})
        if len(cleaned) != n:
            raise ValueError(f"Expected {n} battle questions, got {len(cleaned)}")
        return cleaned
