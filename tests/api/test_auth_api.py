import uuid

import pytest
from fastapi.testclient import TestClient

pytestmark = [pytest.mark.api, pytest.mark.integration]


def test_register_then_login_returns_access_token(fastapi_app):
    """End-to-end API smoke test for authentication.

    Adjust endpoint paths if your auth controller uses different routes.
    Common alternatives:
      /api/auth/register, /auth/register, /api/register
      /api/auth/login,    /auth/login,    /api/login
    """
    client = TestClient(fastapi_app)
    username = f"pytest_user_{uuid.uuid4().hex[:8]}"
    password = "TestPassword123!"

    register_payload = {
        "username": username,
        "email": f"{username}@example.com",
        "password": password,
    }

    register_response = client.post("/api/auth/register", json=register_payload)
    assert register_response.status_code in (200, 201), register_response.text

    login_response = client.post(
        "/api/auth/login",
        data={"username": username, "password": password},
    )

    # If your login endpoint expects JSON instead of form data, replace the call above with:
    # login_response = client.post("/api/auth/login", json={"username": username, "password": password})
    assert login_response.status_code == 200, login_response.text

    body = login_response.json()
    assert "access_token" in body or "token" in body
