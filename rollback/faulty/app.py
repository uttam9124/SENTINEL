from datetime import datetime, timezone

from flask import Flask, jsonify

app = Flask(__name__)

APP_VERSION = "2.0.0"


def current_timestamp():
    return datetime.now(timezone.utc).isoformat()


@app.route("/")
def home():
    return jsonify({
        "project": "SENTINEL",
        "component": "Deployment Rollback System",
        "version": APP_VERSION,
        "release": "faulty",
        "status": "running",
        "timestamp": current_timestamp(),
    })


@app.route("/health")
def health():
    return jsonify({
        "service": "sentinel-rollback",
        "version": APP_VERSION,
        "status": "unhealthy",
        "reason": "Simulated deployment failure",
        "timestamp": current_timestamp(),
    }), 503


@app.route("/ready")
def readiness():
    return jsonify({
        "service": "sentinel-rollback",
        "version": APP_VERSION,
        "ready": False,
    }), 503


@app.route("/status")
def status():
    return jsonify({
        "version": APP_VERSION,
        "release": "faulty",
        "status": "degraded",
        "deployment": "failed",
    }), 503


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8001, debug=False)
