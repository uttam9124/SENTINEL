#!/usr/bin/env bash

set -euo pipefail

CONTAINER_NAME="sentinel-rollback-app"
HEALTH_URL="http://127.0.0.1:8001/health"

EXPECTED_VERSION="${1:-}"

MAX_ATTEMPTS=10
RETRY_INTERVAL=3

if [[ ! "$EXPECTED_VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    echo "Usage: $0 <expected-version>"
    exit 1
fi

if ! docker container inspect "$CONTAINER_NAME" > /dev/null 2>&1; then
    echo "ERROR: Deployment container not found"
    exit 1
fi

echo "========================================"
echo "    SENTINEL DEPLOYMENT HEALTH CHECK"
echo "========================================"
echo "Expected version: $EXPECTED_VERSION"
echo "Maximum attempts: $MAX_ATTEMPTS"
echo "Retry interval: ${RETRY_INTERVAL}s"

START_TIME=$(date +%s)

for ((attempt=1; attempt<=MAX_ATTEMPTS; attempt++)); do

    echo
    echo "Health check attempt: $attempt/$MAX_ATTEMPTS"

    RUNNING=$(docker inspect \
        --format '{{.State.Running}}' \
        "$CONTAINER_NAME" 2>/dev/null || echo "false")

    if [ "$RUNNING" != "true" ]; then
        echo "ERROR: Container is not running"
        exit 1
    fi

    DOCKER_HEALTH=$(docker inspect \
        --format '{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}' \
        "$CONTAINER_NAME" 2>/dev/null || echo "unknown")

    if RESPONSE=$(curl --silent --show-error \
        --fail --max-time 3 "$HEALTH_URL" 2>/dev/null); then

        if printf '%s' "$RESPONSE" | python3 -c '
import json
import sys

try:
    data = json.load(sys.stdin)

    valid = (
        data.get("service") == "sentinel-rollback"
        and data.get("status") == "healthy"
        and data.get("version") == sys.argv[1]
    )

    sys.exit(0 if valid else 1)

except (ValueError, AttributeError):
    sys.exit(1)
' "$EXPECTED_VERSION" && [ "$DOCKER_HEALTH" = "healthy" ]; then

            END_TIME=$(date +%s)
            DURATION=$((END_TIME - START_TIME))

            echo "========================================"
            echo "HEALTH CHECK PASSED"
            echo "Application status: HEALTHY"
            echo "Version: $EXPECTED_VERSION"
            echo "Docker health: $DOCKER_HEALTH"
            echo "Verification time: ${DURATION}s"
            echo "========================================"

            exit 0
        fi
    fi

    echo "Health verification not passed yet"
    echo "Docker health: $DOCKER_HEALTH"

    if [ "$attempt" -lt "$MAX_ATTEMPTS" ]; then
        sleep "$RETRY_INTERVAL"
    fi

done

echo "========================================"
echo "HEALTH CHECK FAILED"
echo "Expected version: $EXPECTED_VERSION"
echo "Deployment is unhealthy or incorrect"
echo "Automatic rollback required"
echo "========================================"

exit 1
