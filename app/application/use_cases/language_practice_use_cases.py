from __future__ import annotations

from app.domain.domain_errors import NotFoundError
from app.domain.domain_events import ChallengeCorrectEvent
from app.domain.domain_policies import ensure_difficulty, ensure_language, ensure_topic
from app.application.interfaces.event_bus_interface import EventBus
from app.application.interfaces.external_service_gateways import AnswerGrader, LanguageTutor
from app.application.interfaces.unit_of_work_interface import UnitOfWork
from app.application.contracts.practice_contracts import (
    ChallengeOutput,
    LeaderboardOutput,
    PracticeOutput,
    SentenceAnalysisOutput,
    StoryMessageOutput,
    StoryStartOutput,
    SubmitChallengeOutput,
)


class LanguagePracticeUseCases:
    """Application interactors for practice, challenges, stories, and sentence analysis."""

    def __init__(self, uow: UnitOfWork, tutor: LanguageTutor, grader: AnswerGrader, event_bus: EventBus) -> None:
        self.uow = uow
        self.tutor = tutor
        self.grader = grader
        self._event_bus = event_bus

    def leaderboard(self) -> LeaderboardOutput:
        with self.uow:
            return LeaderboardOutput(range_days=30, results=self.uow.xp.leaderboard_30_days())

    def practice(self, language: str, topic: str) -> PracticeOutput:
        return PracticeOutput(content=self.tutor.practice(ensure_language(language), ensure_topic(topic)))

    def generate_challenge(self, user_id: int, language: str, topic: str, difficulty: str = "medium") -> ChallengeOutput:
        language = ensure_language(language)
        topic = ensure_topic(topic)
        difficulty = ensure_difficulty(difficulty or "medium")
        challenge = self.tutor.challenge(language, topic, difficulty)
        with self.uow:
            challenge_id = self.uow.challenges.create(user_id, language, topic, challenge["type"], challenge["prompt"], challenge["answer"], difficulty)
            self.uow.commit()
        return ChallengeOutput(challenge_id=challenge_id, type=challenge["type"], prompt=challenge["prompt"], difficulty=difficulty)

    def generate_adaptive_challenge(self, user_id: int, language: str, topic: str | None) -> ChallengeOutput:
        language = ensure_language(language)
        with self.uow:
            selected_topic = (topic or (self.uow.mastery.weakest(user_id, language) or {}).get("topic") or "grammar").lower()
            try:
                selected_topic = ensure_topic(selected_topic)
            except Exception:
                selected_topic = "grammar"
            difficulty = self.uow.mastery.adaptive_difficulty(user_id, language, selected_topic)
            challenge = self.tutor.challenge(language, selected_topic, difficulty)
            challenge_id = self.uow.challenges.create(user_id, language, selected_topic, challenge["type"], challenge["prompt"], challenge["answer"], difficulty)
            self.uow.commit()
        return ChallengeOutput(challenge_id=challenge_id, type=challenge["type"], prompt=challenge["prompt"], difficulty=difficulty)

    def submit_challenge(self, user_id: int, challenge_id: str, answer: str) -> SubmitChallengeOutput:
        with self.uow:
            challenge = self.uow.challenges.get(challenge_id)
            if not challenge or challenge.user_id != user_id:
                raise NotFoundError("Challenge")
            if challenge.awarded:
                return SubmitChallengeOutput(correct=False, xp_awarded=0, answer=challenge.answer)
            ok = self.grader.check(answer, challenge.answer, challenge.q_type)
            self.uow.challenges.finalize(challenge)
            self.uow.mastery.record_result(user_id, challenge.language, challenge.topic, 1.0 if ok else 0.0)
            if ok:
                xp_awarded = self._event_bus.publish(
                    ChallengeCorrectEvent(
                        user_id=user_id,
                        challenge_id=challenge.id,
                        topic=challenge.topic,
                        language=challenge.language,
                        question_type=challenge.q_type,
                        difficulty=challenge.difficulty,
                        first_try=True,
                        duration_seconds=challenge.duration_seconds or 0,
                    )
                )
                self.uow.challenges.mark_awarded(challenge)
                self.uow.commit()
                return SubmitChallengeOutput(correct=True, xp_awarded=xp_awarded, answer=challenge.answer)
            self.uow.review.create_item(user_id, challenge.language, challenge.topic, "CHALLENGE", challenge.id, challenge.prompt, challenge.answer)
            self.uow.commit()
            return SubmitChallengeOutput(correct=False, xp_awarded=0, answer=challenge.answer)

    def start_story(self, user_id: int, language: str) -> StoryStartOutput:
        language = ensure_language(language)
        first = self.tutor.story_start(language)
        with self.uow:
            story_id = self.uow.stories.create(user_id, language, first)
            self.uow.commit()
        return StoryStartOutput(story_id=story_id, assistant=first)

    def story_message(self, user_id: int, story_id: str, user_input: str) -> StoryMessageOutput:
        with self.uow:
            story = self.uow.stories.get(story_id)
            if not story or story.user_id != user_id:
                raise NotFoundError("Story")
            assistant = self.tutor.story_reply(story.language, story.history, user_input)
            self.uow.stories.append(story, user_input, assistant)
            self.uow.commit()
        return StoryMessageOutput(assistant=assistant)

    def sentence_analyzer(self, language: str, text: str) -> SentenceAnalysisOutput:
        return SentenceAnalysisOutput(analysis=self.tutor.sentence_analyze(language, text))
