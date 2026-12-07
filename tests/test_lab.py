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