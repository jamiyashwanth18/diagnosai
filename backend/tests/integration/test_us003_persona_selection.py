"""Integration coverage for US-003: patient persona selection via invite link.

Calls GET /invite/{token}/personas for a valid invite link (AC-007), checks that each
persona's own data stays scoped to that persona (AC-008, NFR-008), and that an invalid or
missing invite token is rejected rather than disclosing a persona list (AC-009).
"""

from fastapi.testclient import TestClient

INVITE_VALID = "INVITE-VALID-001"
PERSONA_001 = "PERSONA-001"
PERSONA_002 = "PERSONA-002"
PATIENT_ANA = "PAT-1001"
PATIENT_BRIAN = "PAT-1002"
INVITE_EXPIRED = "INVITE-EXPIRED-999"


def test_tc044_valid_invite_link_returns_persona_list(client: TestClient) -> None:
    response = client.get(f"/invite/{INVITE_VALID}/personas")

    assert response.status_code == 200, response.text
    personas = response.json()["personas"]
    by_id = {persona["personaId"]: persona for persona in personas}

    assert PERSONA_001 in by_id
    assert by_id[PERSONA_001]["label"] == "Ana Martins"
    assert PERSONA_002 in by_id
    assert by_id[PERSONA_002]["label"] == "Brian Chen"


def test_tc046_selected_personas_data_only_includes_that_personas_records(
    auth_client: TestClient,
) -> None:
    ana_timeline_response = auth_client.get(f"/patients/{PATIENT_ANA}/timeline")
    assert ana_timeline_response.status_code == 200, ana_timeline_response.text
    ana_timeline = ana_timeline_response.json()["timeline"]

    brian_timeline_response = auth_client.get(f"/patients/{PATIENT_BRIAN}/timeline")
    assert brian_timeline_response.status_code == 200, brian_timeline_response.text
    brian_timeline = brian_timeline_response.json()["timeline"]

    assert len(ana_timeline) == 3
    assert len(brian_timeline) == 2

    ana_values = " ".join(
        str(value) for item in ana_timeline for value in item.values() if value is not None
    )
    brian_values = " ".join(
        str(value) for item in brian_timeline for value in item.values() if value is not None
    )

    assert "Brian Chen" not in ana_values
    assert PATIENT_BRIAN not in ana_values
    assert "Ana Martins" not in brian_values
    assert PATIENT_ANA not in brian_values


def test_tc049_invalid_invite_token_is_rejected(client: TestClient) -> None:
    response = client.get(f"/invite/{INVITE_EXPIRED}/personas")

    assert response.status_code == 404, response.text
    assert "personas" not in response.json()


def test_tc050_missing_invite_token_is_rejected(client: TestClient) -> None:
    response = client.get("/invite//personas")

    assert response.status_code == 404, response.text
    assert "personas" not in response.json()
