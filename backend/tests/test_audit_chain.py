"""The audit log must notice edits, deletions and reordering made directly in the database."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session


@pytest.fixture()
def application_id(client: TestClient) -> str:
    created = client.post(
        "/api/v1/applications",
        json={
            "institution_name": "Chain Test College",
            "application_category": "New Institution",
            "academic_year": "2025-2026",
        },
    )
    assert created.status_code == 201, created.text
    app_id = created.json()["id"]
    for _ in range(2):
        assert client.post(f"/api/v1/applications/{app_id}/validate").status_code == 200
    return app_id


def _verify(client: TestClient, app_id: str) -> dict:
    response = client.get(f"/api/v1/applications/{app_id}/audit-trail/verify")
    assert response.status_code == 200, response.text
    return response.json()


def test_untouched_log_is_intact(client: TestClient, application_id: str) -> None:
    result = _verify(client, application_id)
    assert result["intact"] is True
    assert result["checkedEntries"] >= 3


@pytest.mark.parametrize(
    "tampering",
    [
        "UPDATE audit_events SET details = 'nothing to see' WHERE application_id = :a AND chain_index = 1",
        "UPDATE audit_events SET actor = 'someone else' WHERE application_id = :a AND chain_index = 1",
        "DELETE FROM audit_events WHERE application_id = :a AND chain_index = 1",
        "UPDATE audit_events SET chain_index = CASE chain_index WHEN 1 THEN 2 ELSE 1 END "
        "WHERE application_id = :a AND chain_index IN (1, 2)",
    ],
)
def test_tampering_is_detected(
    client: TestClient, db_session: Session, application_id: str, tampering: str
) -> None:
    db_session.execute(text(tampering), {"a": application_id})
    db_session.expire_all()
    result = _verify(client, application_id)
    assert result["intact"] is False
    assert result["firstBrokenPosition"] == 1
