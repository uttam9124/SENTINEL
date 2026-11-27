
import pytest
from unittest.mock import Mock

from recovery import recovery_engine as engine


TOKEN = "sentinel-test-token"

HEADERS = {
    "Authorization": f"Bearer {TOKEN}"
}


@pytest.fixture
def client(monkeypatch, tmp_path):

    monkeypatch.setattr(engine, "WEBHOOK_TOKEN", TOKEN)

    monkeypatch.setattr(
        engine,
        "REPORT_FILE",
        tmp_path / "incidents.jsonl"
    )

    monkeypatch.setattr(
        engine,
        "processed_incidents",
        set()
    )

    monkeypatch.setattr(
        engine,
        "last_recovery_attempt",
        float("-inf")
    )

    monkeypatch.setattr(
        engine.time,
        "sleep",
        lambda seconds: None
    )

    engine.app.config["TESTING"] = True

    return engine.app.test_client()


def alert_payload(
    status="firing",
    alert_name="SentinelApplicationUnhealthy",
    severity="critical",
    fingerprint="test-incident-001"
):

    return {
        "status": status,
        "alerts": [
            {
                "status": status,
                "fingerprint": fingerprint,
                "startsAt": "2026-11-27T00:00:00Z",
                "labels": {
                    "alertname": alert_name,
                    "severity": severity,
                    "service": "sentinel",
                    "environment": "staging",
                    "project": "sentinel",
                    "instance": "app:8000"
                }
            }
        ]
    }


def send_alert(client, payload):

    return client.post(
        "/webhook",
        json=payload,
        headers=HEADERS
    )


def test_home_endpoint(client):

    response = client.get("/")

    assert response.status_code == 200
    assert response.json["status"] == "running"


def test_health_endpoint(client):

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json["status"] == "healthy"


def test_unauthorized_webhook(client):

    response = client.post(
        "/webhook",
        json=alert_payload()
    )

    assert response.status_code == 401


def test_invalid_token(client):

    response = client.post(
        "/webhook",
        json=alert_payload(),
        headers={
            "Authorization": "Bearer invalid-token"
        }
    )

    assert response.status_code == 401


def test_invalid_payload(client):

    response = send_alert(client, {})

    assert response.status_code == 400


def test_unknown_alert_ignored(client, monkeypatch):

    recovery = Mock()

    monkeypatch.setattr(
        engine,
        "execute_recovery",
        recovery
    )

    response = send_alert(
        client,
        alert_payload(alert_name="UnknownAlert")
    )

    assert response.status_code == 200
    assert response.json["results"][0]["status"] == "IGNORED"

    recovery.assert_not_called()


def test_warning_alert_ignored(client, monkeypatch):

    recovery = Mock()

    monkeypatch.setattr(
        engine,
        "execute_recovery",
        recovery
    )

    response = send_alert(
        client,
        alert_payload(
            alert_name="SentinelHighErrorRate",
            severity="warning"
        )
    )

    assert response.json["results"][0]["status"] == "IGNORED"

    recovery.assert_not_called()


def test_resolved_alert(client, monkeypatch):

    recovery = Mock()

    monkeypatch.setattr(
        engine,
        "execute_recovery",
        recovery
    )

    response = send_alert(
        client,
        alert_payload(status="resolved")
    )

    assert response.json["results"][0]["status"] == "ALERT_RESOLVED"

    recovery.assert_not_called()


def test_already_healthy(client, monkeypatch):

    monkeypatch.setattr(
        engine,
        "application_health",
        lambda: "healthy"
    )

    response = send_alert(client, alert_payload())

    assert response.json["results"][0]["status"] == "ALREADY_HEALTHY"


def test_unknown_health(client, monkeypatch):

    monkeypatch.setattr(
        engine,
        "application_health",
        lambda: "unknown"
    )

    response = send_alert(client, alert_payload())

    assert response.json["results"][0]["status"] == "RECOVERY_SKIPPED"


def test_successful_recovery(client, monkeypatch):

    monkeypatch.setattr(
        engine,
        "application_health",
        Mock(side_effect=["unhealthy", "healthy"])
    )

    recovery_response = Mock(status_code=200)

    post_request = Mock(
        return_value=recovery_response
    )

    monkeypatch.setattr(
        engine.requests,
        "post",
        post_request
    )

    response = send_alert(client, alert_payload())

    assert response.status_code == 200
    assert response.json["results"][0]["status"] == "RECOVERY_SUCCESS"

    post_request.assert_called_once()


def test_failed_recovery(client, monkeypatch):

    monkeypatch.setattr(
        engine,
        "application_health",
        lambda: "unhealthy"
    )

    monkeypatch.setattr(
        engine.requests,
        "post",
        Mock(return_value=Mock(status_code=500))
    )

    response = send_alert(client, alert_payload())

    assert response.json["results"][0]["status"] == "RECOVERY_FAILED"


def test_duplicate_incident(client, monkeypatch):

    monkeypatch.setattr(
        engine,
        "application_health",
        Mock(side_effect=["unhealthy", "healthy"])
    )

    post_request = Mock(
        return_value=Mock(status_code=200)
    )

    monkeypatch.setattr(
        engine.requests,
        "post",
        post_request
    )

    first = send_alert(client, alert_payload())
    second = send_alert(client, alert_payload())

    assert first.json["results"][0]["status"] == "RECOVERY_SUCCESS"
    assert second.json["results"][0]["status"] == "DUPLICATE"

    post_request.assert_called_once()


def test_recovery_cooldown(client, monkeypatch):

    monkeypatch.setattr(
        engine,
        "application_health",
        Mock(
            side_effect=[
                "unhealthy",
                "healthy",
                "unhealthy"
            ]
        )
    )

    post_request = Mock(
        return_value=Mock(status_code=200)
    )

    monkeypatch.setattr(
        engine.requests,
        "post",
        post_request
    )

    first = send_alert(
        client,
        alert_payload(fingerprint="incident-001")
    )

    second = send_alert(
        client,
        alert_payload(fingerprint="incident-002")
    )

    assert first.json["results"][0]["status"] == "RECOVERY_SUCCESS"
    assert second.json["results"][0]["status"] == "COOLDOWN_ACTIVE"

    post_request.assert_called_once()


def test_incident_report_created(client, monkeypatch):

    monkeypatch.setattr(
        engine,
        "application_health",
        lambda: "healthy"
    )

    send_alert(client, alert_payload())

    assert engine.REPORT_FILE.exists()

    content = engine.REPORT_FILE.read_text()

    assert "ALREADY_HEALTHY" in content
    assert "SentinelApplicationUnhealthy" in content
