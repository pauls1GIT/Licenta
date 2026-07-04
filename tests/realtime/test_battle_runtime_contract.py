import pytest

pytestmark = [pytest.mark.unit, pytest.mark.realtime]


class FakeRoom:
    def __init__(self):
        self.scores = {"alice": 0, "bob": 0}
        self.messages = []

    def add_score(self, username: str, points: int):
        self.scores[username] += points

    def broadcast(self, event: dict):
        self.messages.append(event)


class FakeGrader:
    def grade(self, answer: str, correct_answer: str) -> bool:
        return answer.strip().lower() == correct_answer.strip().lower()


class BattleRuntimeContractForTest:
    """Small contract for the real BattleRuntime behaviour.

    Replace this with app.presentation.websockets.battle_runtime.BattleRuntime
    after adapting constructor dependencies.
    """

    def __init__(self, grader: FakeGrader):
        self.grader = grader

    def handle_answer(self, room: FakeRoom, username: str, answer: str, correct_answer: str):
        is_correct = self.grader.grade(answer, correct_answer)
        if is_correct:
            room.add_score(username, 10)
        room.broadcast({"type": "round_result", "username": username, "is_correct": is_correct})
        return is_correct


def test_battle_runtime_updates_score_for_correct_answer():
    runtime = BattleRuntimeContractForTest(FakeGrader())
    room = FakeRoom()

    is_correct = runtime.handle_answer(room, "alice", "bonjour", "bonjour")

    assert is_correct is True
    assert room.scores["alice"] == 10
    assert room.messages[-1]["type"] == "round_result"


def test_battle_runtime_does_not_update_score_for_wrong_answer():
    runtime = BattleRuntimeContractForTest(FakeGrader())
    room = FakeRoom()

    is_correct = runtime.handle_answer(room, "alice", "hola", "bonjour")

    assert is_correct is False
    assert room.scores["alice"] == 0
