import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client():
    with TestClient(create_app()) as test_client:
        yield test_client


def test_scada_and_health_are_available(client):
    assert client.get("/").status_code == 200
    assert client.get("/api/health").json() == {"status": "ok"}


def test_mission_demonstrates_unauthenticated_write(client):
    response = client.post("/api/setpoint", json={"value": 95, "actor": "bot atacante"})

    assert response.status_code == 200
    state = client.get("/api/state").json()
    assert state["setpoint"] == 95
    assert state["compromised"] is True


def test_setpoint_rejects_values_outside_the_process_range(client):
    response = client.post("/api/setpoint", json={"value": 500, "actor": "prueba"})

    assert response.status_code == 422


def test_public_demo_is_read_only_and_starts_compromised():
    with TestClient(create_app(public_read_only=True, public_demo=True)) as public_client:
        state = public_client.get("/api/state").json()
        setpoint_response = public_client.post(
            "/api/setpoint",
            json={"value": 10, "actor": "visitante"},
        )
        intent_response = public_client.post("/api/operator-intent", json={"value": 10})

    assert state["public_read_only"] is True
    assert state["compromised"] is True
    assert setpoint_response.status_code == 403
    assert intent_response.status_code == 403