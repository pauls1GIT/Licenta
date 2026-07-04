"""Learning Plan controller — DAG-based structured language learning endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from app.application.use_cases.learning_plan_use_cases import LearningPlanUseCases
from app.presentation.api.composition_root import get_current_user, get_learning_plan_use_cases

router = APIRouter(prefix="/learning-plan", tags=["learning-plan"])


# ---------------------------------------------------------------------------
# Request models
# ---------------------------------------------------------------------------

class StartModuleRequest(BaseModel):
    module_id: str
    language: str
    mode: str = "LEARN"  # "LEARN" | "REVISION"


class SubmitExerciseRequest(BaseModel):
    criterion_id: str
    user_answer: str
    response_time_ms: int | None = None


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.get("/{language}")
def get_plan(
    language: str,
    current_user=Depends(get_current_user),
    use_cases: LearningPlanUseCases = Depends(get_learning_plan_use_cases),
):
    """Return the full learning plan DAG for a language with per-user progress."""
    return use_cases.get_plan(current_user.id, language)


@router.post("/start")
def start_module(
    body: StartModuleRequest,
    current_user=Depends(get_current_user),
    use_cases: LearningPlanUseCases = Depends(get_learning_plan_use_cases),
):
    """Start a new LEARN or REVISION attempt on a module for a specific target language."""
    return use_cases.start_module(current_user.id, body.module_id, body.language, body.mode)


@router.get("/session/{attempt_id}")
def get_module_session(
    attempt_id: str,
    criterion_id: str | None = Query(None, description="Target a specific criterion for the next exercise"),
    current_user=Depends(get_current_user),
    use_cases: LearningPlanUseCases = Depends(get_learning_plan_use_cases),
):
    """Get the current session state and a freshly generated exercise.

    Pass ?criterion_id=<id> to force the exercise to target a specific criterion.
    """
    return use_cases.get_module_session(current_user.id, attempt_id, target_criterion_id=criterion_id)


@router.post("/session/{attempt_id}/submit")
def submit_exercise(
    attempt_id: str,
    body: SubmitExerciseRequest,
    current_user=Depends(get_current_user),
    use_cases: LearningPlanUseCases = Depends(get_learning_plan_use_cases),
):
    """Submit an answer. The backend evaluates it, updates criterion progress, and awards XP."""
    return use_cases.submit_exercise_result(
        user_id=current_user.id,
        attempt_id=attempt_id,
        criterion_id=body.criterion_id,
        user_answer=body.user_answer,
        response_time_ms=body.response_time_ms,
    )


@router.post("/session/{attempt_id}/complete")
def complete_module(
    attempt_id: str,
    current_user=Depends(get_current_user),
    use_cases: LearningPlanUseCases = Depends(get_learning_plan_use_cases),
):
    """Explicitly mark a module as complete (only if all criteria are passed)."""
    return use_cases.complete_module(current_user.id, attempt_id)


@router.post("/{module_id}/revise")
def start_revision(
    module_id: str,
    language: str,
    current_user=Depends(get_current_user),
    use_cases: LearningPlanUseCases = Depends(get_learning_plan_use_cases),
):
    """Start a revision attempt on an already-completed module."""
    return use_cases.start_revision(current_user.id, module_id, language)


@router.get("/{language}/{module_id}/history")
def get_module_history(
    language: str,
    module_id: str,
    current_user=Depends(get_current_user),
    use_cases: LearningPlanUseCases = Depends(get_learning_plan_use_cases),
):
    """Return the full learning history for a module: all attempts with stats and lifetime criterion progress."""
    return use_cases.get_module_history(current_user.id, module_id, language)


@router.get("/{language}/{module_id}/history/{criterion_id}")
def get_criterion_history(
    language: str,
    module_id: str,
    criterion_id: str,
    current_user=Depends(get_current_user),
    use_cases: LearningPlanUseCases = Depends(get_learning_plan_use_cases),
):
    """Return the full exercise-by-exercise history for a single criterion across all attempts."""
    return use_cases.get_criterion_history(current_user.id, module_id, criterion_id, language)


@router.get("/{language}/{module_id}/lessons/{criterion_id}")
def get_criterion_lesson(
    language: str,
    module_id: str,
    criterion_id: str,
    use_cases: LearningPlanUseCases = Depends(get_learning_plan_use_cases),
):
    """Return (and lazily generate) the lesson for a specific module criterion.

    Lessons are NOT user-specific — they are shared content generated once
    per (module_id, criterion_id, language) triple.  The first call may take
    a few seconds while the LLM generates the lesson; subsequent calls are
    instant (served from the database).
    """
    return use_cases.get_criterion_lesson(module_id, criterion_id, language)


