"""The whole login path with the real guard: password, cookie, protected data, logout."""

from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient

from app.routes.auth import require_reviewer
from app.services.auth import generate_token

EMAIL, PASSWORD = "flow.reviewer@example.com", "flow-test-password-1"


@pytest.fixture()
def real_client(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """Same isolated app as other tests, but with the login guard switched back on."""
    monkeypatch.setenv("APPROVED_EMAILS", EMAIL)
    monkeypatch.delenv("ALLOW_MOCK_GOOGLE_TOKENS")
    client.app.dependency_overrides.pop(require_reviewer)
    return client


def _register(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/register", json={"email": EMAIL, "password": PASSWORD, "name": "Flow Reviewer"}
    )
    assert response.status_code == 200, response.text
    client.cookies.clear()


def test_login_cookie_opens_protected_data_until_logout(real_client: TestClient) -> None:
    _register(real_client)
    assert real_client.get("/api/v1/submissions").status_code == 401

    response = real_client.post("/api/v1/auth/login", json={"email": EMAIL, "password": PASSWORD})
    assert response.status_code == 200
    assert "httponly" in response.headers["set-cookie"].lower()
    assert PASSWORD not in response.text
    assert real_client.get("/api/v1/auth/me").json()["email"] == EMAIL
    assert real_client.get("/api/v1/submissions").status_code == 200

    real_client.post("/api/v1/auth/logout")
    assert real_client.get("/api/v1/submissions").status_code == 401


def test_wrong_password_and_forged_token_stay_out(real_client: TestClient) -> None:
    _register(real_client)
    wrong = real_client.post("/api/v1/auth/login", json={"email": EMAIL, "password": "wrong-password"})
    assert wrong.status_code == 401
    assert "set-cookie" not in wrong.headers

    forged = generate_token("rev-001")[:-4] + "0000"
    response = real_client.get("/api/v1/submissions", headers={"Authorization": f"Bearer {forged}"})
    assert response.status_code == 401


def test_every_data_route_needs_login(real_client: TestClient) -> None:
    open_paths = re.compile(r"^(/api(/v1)?)?/(health|auth/)")
    checked = 0
    for path, operations in real_client.app.openapi()["paths"].items():
        if open_paths.match(path):
            continue
        for method in operations:
            response = real_client.request(method, re.sub(r"{[^}]+}", "1", path))
            assert response.status_code == 401, f"{method.upper()} {path} answered {response.status_code}"
            checked += 1
    assert checked > 50


def test_unsigned_google_token_is_rejected_by_default(real_client: TestClient) -> None:
    response = real_client.post(
        "/api/v1/auth/google", json={"credential": f"mock-google-token:{EMAIL}:true:x", "clientId": "x"}
    )
    assert response.status_code == 401
    assert "set-cookie" not in response.headers
