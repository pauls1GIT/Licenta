import pytest
from fastapi.testclient import TestClient

pytestmark = [pytest.mark.api, pytest.mark.integration]


def test_learning_plan_requires_authentication(fastapi_app):
    """The structured learning plan should not be public user data."""
    client = TestClient(fastapi_app)

    response = client.get("/api/learning-plan/Dutch")

    assert response.status_code in (401, 403)


def test_start_module_requires_authentication(fastapi_app):
    """Starting a module should require a logged-in user."""
    client = TestClient(fastapi_app)

    response = client.post(
        "/api/learning-plan/start",
        json={
            "language": "Dutch",
            "module_id": "intro-basics",
            "mode": "learn",
        },
    )

    assert response.status_code in (401, 403)