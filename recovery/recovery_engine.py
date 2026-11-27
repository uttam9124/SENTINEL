
import os
import time
import json
import hmac
import logging
import threading

from datetime import datetime, timezone
from pathlib import Path

import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024

APP_URL = os.getenv(
    "SENTINEL_APP_URL",
    "http://127.0.0.1:8000"
).rstrip("/")

WEBHOOK_TOKEN = os.getenv("RECOVERY_WEBHOOK_TOKEN", "")

COOLDOWN_SECONDS = 60
MAX_HEALTH_CHECKS = 5
HEALTH_CHECK_INTERVAL = 3

LOG_DIR = Path(
    os.getenv(
        "RECOVERY_LOG_DIR",
        str(Path(__file__).parent / "logs")
    )
)

LOG_DIR.mkdir(parents=True, exist_ok=True)

REPORT_FILE = LOG_DIR / "incidents.jsonl"

AUTHORIZED_ALERT = "SentinelApplicationUnhealthy"

processed_incidents = set()
last_recovery_attempt = float("-inf")
recovery_lock = threading.Lock()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger("sentinel-recovery")


def current_timestamp():
    return datetime.now(timezone.utc).isoformat()


def write_report(alert_name, fingerprint, status,
                 message, duration=0):

    report = {
        "timestamp": current_timestamp(),
        "alertname": alert_name,
        "fingerprint": fingerprint,
        "status": status,
        "message": message,
        "duration_seconds": round(duration, 2)
    }

    with REPORT_FILE.open("a", encoding="utf-8") as file:
        file.write(json.dumps(report) + "\n")

    logger.info("%s | %s | %s", alert_name, status, message)

    return report


def application_health():

    try:
        response = requests.get(
            f"{APP_URL}/health",
            timeout=5,
            allow_redirects=False
        )

        status = response.json().get("status")

        if response.status_code == 200 and status == "healthy":
            return "healthy"

        if response.status_code == 503 and status == "unhealthy":
            return "unhealthy"

    except (requests.RequestException, ValueError):
        pass

    return "unknown"


def execute_recovery(alert_name, fingerprint):

    started = time.monotonic()

    try:
        response = requests.post(
            f"{APP_URL}/simulate/recovery",
            timeout=5,
            allow_redirects=False
        )

        if response.status_code != 200:
            raise RuntimeError(
                f"Recovery endpoint returned HTTP "
                f"{response.status_code}"
            )

        for attempt in range(MAX_HEALTH_CHECKS):

            if application_health() == "healthy":
                return write_report(
                    alert_name,
                    fingerprint,
                    "RECOVERY_SUCCESS",
                    "Application health restored automatically",
                    time.monotonic() - started
                )

            if attempt < MAX_HEALTH_CHECKS - 1:
                time.sleep(HEALTH_CHECK_INTERVAL)

        return write_report(
            alert_name,
            fingerprint,
            "RECOVERY_FAILED",
            "Application health verification failed",
            time.monotonic() - started
        )

    except (requests.RequestException, RuntimeError) as error:

        return write_report(
            alert_name,
            fingerprint,
            "RECOVERY_FAILED",
            str(error),
            time.monotonic() - started
        )


@app.route("/", methods=["GET"])
def home():

    return jsonify({
        "service": "SENTINEL Recovery Engine",
        "version": "1.0.0",
        "status": "running",
        "timestamp": current_timestamp()
    })


@app.route("/health", methods=["GET"])
def health():

    return jsonify({
        "service": "sentinel-recovery",
        "status": "healthy",
        "timestamp": current_timestamp()
    })


@app.route("/webhook", methods=["POST"])
def webhook():

    global last_recovery_attempt

    supplied_token = request.headers.get(
        "Authorization", ""
    )

    expected_token = f"Bearer {WEBHOOK_TOKEN}"

    if not WEBHOOK_TOKEN or not hmac.compare_digest(
        supplied_token.encode(),
        expected_token.encode()
    ):
        return jsonify({
            "error": "Unauthorized webhook request"
        }), 401

    payload = request.get_json(silent=True)

    if not isinstance(payload, dict):
        return jsonify({
            "error": "Invalid alert payload"
        }), 400

    alerts = payload.get("alerts")

    if not isinstance(alerts, list) or not alerts:
        return jsonify({
            "error": "Missing alerts"
        }), 400

    results = []

    with recovery_lock:

        for alert in alerts:

            if not isinstance(alert, dict):
                continue

            labels = alert.get("labels", {})

            if not isinstance(labels, dict):
                continue

            alert_name = labels.get("alertname", "unknown")
            severity = labels.get("severity", "unknown")
            fingerprint = alert.get("fingerprint")
            starts_at = alert.get("startsAt")
            alert_status = alert.get("status")

            if not isinstance(fingerprint, str) or not fingerprint:
                continue

            if not isinstance(starts_at, str) or not starts_at:
                continue

            incident_id = (fingerprint, starts_at)

            if alert_status == "resolved":

                processed_incidents.discard(incident_id)

                results.append(write_report(
                    alert_name,
                    fingerprint,
                    "ALERT_RESOLVED",
                    "No recovery action required"
                ))

                continue

            if (
                alert_status != "firing"
                or alert_name != AUTHORIZED_ALERT
                or severity != "critical"
                or labels.get("service") != "sentinel"
                or labels.get("environment") != "staging"
                or labels.get("project") != "sentinel"
                or labels.get("instance") != "app:8000"
            ):

                results.append(write_report(
                    alert_name,
                    fingerprint,
                    "IGNORED",
                    "Alert is not authorized for recovery"
                ))

                continue

            if incident_id in processed_incidents:

                results.append(write_report(
                    alert_name,
                    fingerprint,
                    "DUPLICATE",
                    "Incident already processed"
                ))

                continue

            health_status = application_health()

            if health_status == "healthy":

                processed_incidents.add(incident_id)

                results.append(write_report(
                    alert_name,
                    fingerprint,
                    "ALREADY_HEALTHY",
                    "Application does not require recovery"
                ))

                continue

            if health_status != "unhealthy":

                results.append(write_report(
                    alert_name,
                    fingerprint,
                    "RECOVERY_SKIPPED",
                    "Application health could not be confirmed"
                ))

                continue

            elapsed = time.monotonic() - last_recovery_attempt

            if elapsed < COOLDOWN_SECONDS:

                results.append(write_report(
                    alert_name,
                    fingerprint,
                    "COOLDOWN_ACTIVE",
                    "Recovery cooldown is active"
                ))

                continue

            last_recovery_attempt = time.monotonic()

            result = execute_recovery(
                alert_name,
                fingerprint
            )

            if result["status"] == "RECOVERY_SUCCESS":
                processed_incidents.add(incident_id)

            results.append(result)

    return jsonify({
        "status": "processed",
        "results": results,
        "timestamp": current_timestamp()
    })


if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=8080,
        debug=False
    )
