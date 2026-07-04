"""SQLAlchemy implementation of the LearningPlanRepository port."""
from __future__ import annotations

import json
from datetime import datetime

from sqlalchemy.orm import Session

from app.infrastructure.db import sqlalchemy_models as models


class SQLAlchemyLearningPlanRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_completed_module_ids(self, user_id: int, language: str) -> set[str]:
        rows = (
            self.db.query(models.LearningModuleAttempt.module_id)
            .filter(
                models.LearningModuleAttempt.user_id == user_id,
                models.LearningModuleAttempt.language == language.lower(),
                models.LearningModuleAttempt.status == "COMPLETED",
                models.LearningModuleAttempt.mode == "LEARN",
            )
            .distinct()
            .all()
        )
        return {row.module_id for row in rows}

    def get_active_attempt(self, user_id: int, module_id: str, language: str):
        return (
            self.db.query(models.LearningModuleAttempt)
            .filter(
                models.LearningModuleAttempt.user_id == user_id,
                models.LearningModuleAttempt.module_id == module_id,
                models.LearningModuleAttempt.language == language.lower(),
                models.LearningModuleAttempt.status == "IN_PROGRESS",
            )
            .order_by(models.LearningModuleAttempt.started_at.desc())
            .first()
        )

    def create_attempt(
        self,
        user_id: int,
        module_id: str,
        module_version: int,
        language: str,
        mode: str,
    ):
        attempt = models.LearningModuleAttempt(
            user_id=user_id,
            module_id=module_id,
            module_version=module_version,
            language=language.lower(),
            mode=mode.upper(),
            status="IN_PROGRESS",
        )
        self.db.add(attempt)
        self.db.flush()
        return attempt

    def get_attempt(self, attempt_id: str, user_id: int):
        return (
            self.db.query(models.LearningModuleAttempt)
            .filter(
                models.LearningModuleAttempt.id == attempt_id,
                models.LearningModuleAttempt.user_id == user_id,
            )
            .first()
        )

    def complete_attempt(self, attempt):
        attempt.status = "COMPLETED"
        attempt.completed_at = datetime.utcnow()
        self.db.flush()
        return attempt

    def abandon_attempt(self, attempt):
        attempt.status = "ABANDONED"
        self.db.flush()
        return attempt

    def get_criterion_progress(self, user_id: int, module_id: str, language: str) -> list:
        """Return criterion progress rows scoped to a specific (user, module, language) triple."""
        return (
            self.db.query(models.LearningCriterionProgress)
            .filter(
                models.LearningCriterionProgress.user_id == user_id,
                models.LearningCriterionProgress.module_id == module_id,
                models.LearningCriterionProgress.language == language.lower(),
            )
            .all()
        )

    def upsert_criterion_progress(
        self,
        user_id: int,
        module_id: str,
        criterion_id: str,
        passed: bool,
        language: str,
    ):
        now = datetime.utcnow()
        row = (
            self.db.query(models.LearningCriterionProgress)
            .filter(
                models.LearningCriterionProgress.user_id == user_id,
                models.LearningCriterionProgress.module_id == module_id,
                models.LearningCriterionProgress.criterion_id == criterion_id,
                models.LearningCriterionProgress.language == language.lower(),
            )
            .first()
        )
        if not row:
            row = models.LearningCriterionProgress(
                user_id=user_id,
                module_id=module_id,
                criterion_id=criterion_id,
                language=language.lower(),
                passed=False,
                attempts=0,
            )
            self.db.add(row)

        row.attempts += 1
        row.last_attempted_at = now

        # Criterion progress only upgrades — never reverts a previously passed criterion
        if passed and not row.passed:
            row.passed = True
            row.first_passed_at = now

        self.db.flush()
        return row

    def log_telemetry(
        self,
        attempt_id: str,
        criterion_id: str | None,
        event_type: str,
        is_correct: bool | None,
        response_time_ms: int | None,
        payload: dict,
    ) -> None:
        event = models.LearningTelemetryEvent(
            attempt_id=attempt_id,
            criterion_id=criterion_id,
            event_type=event_type,
            is_correct=is_correct,
            response_time_ms=response_time_ms,
            payload_json=json.dumps(payload, ensure_ascii=False),
        )
        self.db.add(event)
        self.db.flush()

    def get_telemetry_events(
        self,
        attempt_id: str,
        event_type: str | None = None,
        criterion_id: str | None = None,
    ) -> list:
        q = self.db.query(models.LearningTelemetryEvent).filter(
            models.LearningTelemetryEvent.attempt_id == attempt_id
        )
        if event_type:
            q = q.filter(models.LearningTelemetryEvent.event_type == event_type)
        if criterion_id:
            q = q.filter(models.LearningTelemetryEvent.criterion_id == criterion_id)
        return q.order_by(models.LearningTelemetryEvent.created_at.desc()).all()

    # -- History queries ------------------------------------------------------

    def get_attempts_for_module(
        self,
        user_id: int,
        module_id: str,
        language: str,
        limit: int = 50,
    ) -> list:
        """All attempts for a user+module+language triple, newest first."""
        return (
            self.db.query(models.LearningModuleAttempt)
            .filter(
                models.LearningModuleAttempt.user_id == user_id,
                models.LearningModuleAttempt.module_id == module_id,
                models.LearningModuleAttempt.language == language.lower(),
            )
            .order_by(models.LearningModuleAttempt.started_at.desc())
            .limit(limit)
            .all()
        )

    def get_all_telemetry_for_criterion(
        self,
        user_id: int,
        module_id: str,
        criterion_id: str,
        language: str,
    ) -> list:
        """All EXERCISE_ANSWER events for a criterion across all attempts, oldest first.

        Returns plain dicts enriched with attempt metadata so the caller never
        needs to do a second query.
        """
        rows = (
            self.db.query(
                models.LearningTelemetryEvent,
                models.LearningModuleAttempt.mode,
                models.LearningModuleAttempt.started_at.label("attempt_started_at"),
            )
            .join(
                models.LearningModuleAttempt,
                models.LearningTelemetryEvent.attempt_id == models.LearningModuleAttempt.id,
            )
            .filter(
                models.LearningModuleAttempt.user_id == user_id,
                models.LearningModuleAttempt.module_id == module_id,
                models.LearningModuleAttempt.language == language.lower(),
                models.LearningTelemetryEvent.criterion_id == criterion_id,
                models.LearningTelemetryEvent.event_type == "EXERCISE_ANSWER",
            )
            .order_by(models.LearningTelemetryEvent.created_at.asc())
            .all()
        )

        result = []
        for event, mode, attempt_started_at in rows:
            try:
                payload = json.loads(event.payload_json or "{}")
            except (json.JSONDecodeError, TypeError):
                payload = {}
            result.append({
                "attempt_id": event.attempt_id,
                "attempt_mode": mode,
                "attempt_started_at": attempt_started_at.isoformat() if attempt_started_at else None,
                "exercise_type": payload.get("exercise_type", ""),
                "prompt": payload.get("exercise_prompt", ""),
                "user_answer": payload.get("user_answer", ""),
                "correct_answer": payload.get("correct_answer", ""),
                "is_correct": bool(event.is_correct),
                "response_time_ms": event.response_time_ms,
                "answered_at": event.created_at.isoformat() if event.created_at else None,
            })
        return result

