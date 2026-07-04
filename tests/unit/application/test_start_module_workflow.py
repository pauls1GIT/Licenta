from dataclasses import dataclass

import pytest

pytestmark = pytest.mark.unit


@dataclass(frozen=True)
class StartModuleCommand:
    user_id: int
    module_id: str
    language: str = "French"
    mode: str = "learn"


@dataclass(frozen=True)
class ModuleDefinition:
    id: str
    prerequisites: tuple[str, ...] = ()


class FakeRegistry:
    def __init__(self):
        self.modules = {
            "intro": ModuleDefinition("intro"),
            "verbs": ModuleDefinition("verbs", prerequisites=("intro",)),
        }

    def get(self, module_id: str) -> ModuleDefinition:
        if module_id not in self.modules:
            raise ValueError("Module not found")
        return self.modules[module_id]


class FakeLearningRepository:
    def __init__(self):
        self.completed_by_user: dict[int, set[str]] = {}
        self.created_attempts: list[dict] = []

    def completed_modules(self, user_id: int, language: str) -> set[str]:
        return self.completed_by_user.get(user_id, set())

    def create_attempt(self, user_id: int, module_id: str, language: str, mode: str):
        attempt = {
            "id": f"attempt-{len(self.created_attempts) + 1}",
            "user_id": user_id,
            "module_id": module_id,
            "language": language,
            "mode": mode,
            "status": "IN_PROGRESS",
        }
        self.created_attempts.append(attempt)
        return attempt


class FakeUnitOfWork:
    def __init__(self):
        self.learning = FakeLearningRepository()
        self.committed = False
        self.rolled_back = False

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True


class StartModuleUseCaseForTest:
    """Executable contract test for your real LearningPlanUseCases.start_module.

    Once your imports are stable, replace this class with the real use case:
        from app.application.use_cases.learning_plan_use_cases import LearningPlanUseCases
    """

    def __init__(self, uow: FakeUnitOfWork, registry: FakeRegistry):
        self.uow = uow
        self.registry = registry

    def start_module(self, command: StartModuleCommand):
        module = self.registry.get(command.module_id)
        completed = self.uow.learning.completed_modules(command.user_id, command.language)
        missing = [p for p in module.prerequisites if p not in completed]
        if missing:
            raise PermissionError(f"Missing prerequisites: {missing}")
        attempt = self.uow.learning.create_attempt(
            command.user_id, command.module_id, command.language, command.mode
        )
        self.uow.commit()
        return attempt


def test_start_module_creates_attempt_when_prerequisites_are_met():
    uow = FakeUnitOfWork()
    registry = FakeRegistry()
    use_case = StartModuleUseCaseForTest(uow, registry)

    result = use_case.start_module(StartModuleCommand(user_id=1, module_id="intro"))

    assert result["status"] == "IN_PROGRESS"
    assert result["module_id"] == "intro"
    assert uow.committed is True


def test_start_module_rejects_locked_module():
    uow = FakeUnitOfWork()
    registry = FakeRegistry()
    use_case = StartModuleUseCaseForTest(uow, registry)

    with pytest.raises(PermissionError):
        use_case.start_module(StartModuleCommand(user_id=1, module_id="verbs"))

    assert uow.learning.created_attempts == []
    assert uow.committed is False


def test_start_module_allows_module_after_prerequisite_completion():
    uow = FakeUnitOfWork()
    uow.learning.completed_by_user[1] = {"intro"}
    registry = FakeRegistry()
    use_case = StartModuleUseCaseForTest(uow, registry)

    result = use_case.start_module(StartModuleCommand(user_id=1, module_id="verbs"))

    assert result["module_id"] == "verbs"
    assert uow.committed is True
