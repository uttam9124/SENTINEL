import importlib

import pytest

sentinel = importlib.import_module("app.app")


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(sentinel, "SIMULATION_ENABLED", True)
    monkeypatch.setattr(sentinel, "application_healthy", True)

    sentinel.APP_HEALTH.set(1)
    sentinel.app.config["TESTING"] = True

    with sentinel.app.test_client() as client:
        yield client

    sentinel.APP_HEALTH.set(1)


def test_home(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json["project"] == "SENTINEL"


def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json["status"] == "healthy"


def test_readiness(client):
    response = client.get("/ready")

    assert response.status_code == 200
    assert response.json["ready"] is True


def test_status(client):
    response = client.get("/status")

    assert response.status_code == 200
    assert response.json["status"] == "operational"


def test_metrics(client):
    response = client.get("/metrics")

    assert response.status_code == 200
    assert b"sentinel_application_health 1.0" in response.data
    assert b"sentinel_incidents_total" in response.data


def test_failure_simulation(client):
    response = client.post("/simulate/failure")

    assert response.status_code == 200
    assert response.json["event"] == "INCIDENT_TRIGGERED"

    health = client.get("/health")
    assert health.status_code == 503

    readiness = client.get("/ready")
    assert readiness.status_code == 503
    assert readiness.json["ready"] is False

    metrics = client.get("/metrics")
    assert b"sentinel_application_health 0.0" in metrics.data


def test_recovery_simulation(client):
    client.post("/simulate/failure")

    response = client.post("/simulate/recovery")

    assert response.status_code == 200
    assert response.json["event"] == "RECOVERY_COMPLETED"

    health = client.get("/health")
    assert health.status_code == 200
    assert health.json["status"] == "healthy"

    metrics = client.get("/metrics")
    assert b"sentinel_application_health 1.0" in metrics.data


def test_simulation_disabled(client, monkeypatch):
    monkeypatch.setattr(sentinel, "SIMULATION_ENABLED", False)

    failure = client.post("/simulate/failure")
    recovery = client.post("/simulate/recovery")

    assert failure.status_code == 403
    assert recovery.status_code == 403

    assert client.get("/health").status_code == 200
