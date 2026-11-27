import os
import time
from datetime import datetime, timezone

from flask import Flask, jsonify, request, Response
from prometheus_client import (
    Counter,
    Gauge,
    Histogram,
    generate_latest,
    CONTENT_TYPE_LATEST,
)

app = Flask(__name__)

START_TIME = time.time()
APP_VERSION = os.getenv("APP_VERSION", "1.0.0")
ENVIRONMENT = os.getenv("APP_ENV", "development")
SIMULATION_ENABLED = os.getenv("ENABLE_SIMULATION", "false").lower() == "true"

application_healthy = True

# Prometheus metrics
REQUEST_COUNT = Counter(
    "sentinel_http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"],
)

REQUEST_LATENCY = Histogram(
    "sentinel_http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["endpoint"],
)

APP_HEALTH = Gauge(
    "sentinel_application_health",
    "Application health: 1 healthy, 0 unhealthy",
)

APP_UPTIME = Gauge(
    "sentinel_application_uptime_seconds",
    "Application uptime in seconds",
)

INCIDENT_COUNT = Counter(
    "sentinel_incidents_total",
    "Total simulated application incidents",
)

APP_HEALTH.set(1)


def current_timestamp():
    return datetime.now(timezone.utc).isoformat()


@app.before_request
def before_request():
    request.start_time = time.perf_counter()


@app.after_request
def after_request(response):
    endpoint = request.url_rule.rule if request.url_rule else "unknown"

    REQUEST_COUNT.labels(
        method=request.method,
        endpoint=endpoint,
        status=str(response.status_code),
    ).inc()

    REQUEST_LATENCY.labels(
        endpoint=endpoint
    ).observe(time.perf_counter() - request.start_time)

    return response


@app.route("/")
def home():
    return jsonify({
        "project": "SENTINEL",
        "description": "Automated Production Incident Response Platform",
        "version": APP_VERSION,
        "environment": ENVIRONMENT,
        "status": "running",
        "timestamp": current_timestamp(),
    })


@app.route("/health")
def health():
    return jsonify({
        "service": "sentinel",
        "status": "healthy" if application_healthy else "unhealthy",
        "timestamp": current_timestamp(),
    }), 200 if application_healthy else 503


@app.route("/ready")
def readiness():
    return jsonify({
        "service": "sentinel",
        "ready": application_healthy,
        "timestamp": current_timestamp(),
    }), 200 if application_healthy else 503


@app.route("/status")
def status():
    return jsonify({
        "application": "SENTINEL",
        "version": APP_VERSION,
        "environment": ENVIRONMENT,
        "status": "operational" if application_healthy else "degraded",
        "uptime_seconds": round(time.time() - START_TIME, 2),
        "timestamp": current_timestamp(),
    })


@app.route("/metrics")
def metrics():
    APP_UPTIME.set(time.time() - START_TIME)

    return Response(
        generate_latest(),
        content_type=CONTENT_TYPE_LATEST,
    )


@app.route("/simulate/failure", methods=["POST"])
def simulate_failure():
    global application_healthy

    if not SIMULATION_ENABLED:
        return jsonify({"error": "Simulation disabled"}), 403

    if application_healthy:
        application_healthy = False
        APP_HEALTH.set(0)
        INCIDENT_COUNT.inc()

    return jsonify({
        "event": "INCIDENT_TRIGGERED",
        "status": "unhealthy",
        "message": "Application failure simulated",
        "timestamp": current_timestamp(),
    })


@app.route("/simulate/recovery", methods=["POST"])
def simulate_recovery():
    global application_healthy

    if not SIMULATION_ENABLED:
        return jsonify({"error": "Simulation disabled"}), 403

    application_healthy = True
    APP_HEALTH.set(1)

    return jsonify({
        "event": "RECOVERY_COMPLETED",
        "status": "healthy",
        "message": "Application health restored",
        "timestamp": current_timestamp(),
    })


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=8000,
        debug=False,
    )
