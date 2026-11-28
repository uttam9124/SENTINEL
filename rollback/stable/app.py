from datetime import datetime, timezone

from flask import Flask, jsonify

app = Flask(__name__)

APP_VERSION = "1.0.0"


def current_timestamp():
    return datetime.now(timezone.utc).isoformat()


@app.route("/")
def home():
    return jsonify({
        "project": "SENTINEL",
        "component": "Deployment Rollback System",
        "version": APP_VERSION,
        "release": "stable",
        "status": "running",
        "timestamp": current_timestamp(),
    })


@app.route("/health")
def health():
    return jsonify({
        "service": "sentinel-rollback",
        "version": APP_VERSION,
        "status": "healthy",
        "timestamp": current_timestamp(),
    }), 200


@app.route("/ready")
def readiness():
    return jsonify({
        "service": "sentinel-rollback",
        "version": APP_VERSION,
        "ready": True,
    }), 200


@app.route("/status")
def status():
    return jsonify({
        "version": APP_VERSION,
        "release": "stable",
        "status": "operational",
        "deployment": "successful",
    })


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8001, debug=False)
