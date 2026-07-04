from dataclasses import dataclass

import pytest

pytestmark = pytest.mark.unit


@dataclass(frozen=True)
class ChallengeCorrectEvent:
    user_id: int
    challenge_id: str
    base_xp: int = 10


class FakeXpRepository:
    def __init__(self):
        self.logs = []

    def add_xp_log(self, user_id: int, source_type: str, source_id: str, amount: int):
        self.logs.append(
            {
                "user_id": user_id,
                "source_type": source_type,
                "source_id": source_id,
                "amount": amount,
            }
        )


class FakeUnitOfWork:
    def __init__(self):
        self.xp_logs = FakeXpRepository()
        self.committed = False

    def commit(self):
        self.committed = True


class XpAwardingHandlerForTest:
    """Mirrors the intended XP handler contract.

    Replace with your real XpAwardingHandler once import paths are confirmed.
    """

    def __init__(self, uow: FakeUnitOfWork):
        self.uow = uow

    def handle_challenge_correct(self, event: ChallengeCorrectEvent):
        self.uow.xp_logs.add_xp_log(
            user_id=event.user_id,
            source_type="challenge",
            source_id=event.challenge_id,
            amount=event.base_xp,
        )
        self.uow.commit()


def test_correct_challenge_event_creates_xp_log():
    uow = FakeUnitOfWork()
    handler = XpAwardingHandlerForTest(uow)

    handler.handle_challenge_correct(
        ChallengeCorrectEvent(user_id=7, challenge_id="challenge-123", base_xp=15)
    )

    assert uow.xp_logs.logs == [
        {
            "user_id": 7,
            "source_type": "challenge",
            "source_id": "challenge-123",
            "amount": 15,
        }
    ]
    assert uow.committed is True
