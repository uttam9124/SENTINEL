#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

CONTAINER_NAME="sentinel-rollback-app"
IMAGE_NAME="sentinel-rollback"

TARGET_VERSION="${1:-}"

if [[ ! "$TARGET_VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    echo "Usage: $0 <target-version>"
    exit 1
fi

START_TIME=$SECONDS
PREVIOUS_VERSION="unknown"
PREVIOUS_IMAGE_ID=""

generate_report() {
    local status="$1"
    local active_version="$2"
    local exit_code="$3"
    local duration=$((SECONDS - START_TIME))

    if ! python3 "$SCRIPT_DIR/deployment_report.py" \
        --previous "$PREVIOUS_VERSION" \
        --target "$TARGET_VERSION" \
        --active "$active_version" \
        --status "$status" \
        --duration "$duration" \
        --exit-code "$exit_code"; then

        echo "ERROR: Deployment report could not be saved" >&2
        return 1
    fi
}

reject_deployment() {
    echo "DEPLOYMENT REJECTED: $1"

    generate_report \
        "DEPLOYMENT_REJECTED" \
        "unknown" 1 || true

    exit 1
}

echo "========================================"
echo "     SENTINEL AUTOMATIC ROLLBACK"
echo "========================================"

# Prevent simultaneous rollback operations
exec 9>/tmp/sentinel-rollback.lock

if ! flock -n 9; then
    reject_deployment "Another operation is running"
fi

# Verify existing deployment
if ! docker container inspect \
    "$CONTAINER_NAME" > /dev/null 2>&1; then

    reject_deployment "Stable deployment not found"
fi

OWNER=$(docker inspect \
    --format '{{index .Config.Labels "sentinel.component"}}' \
    "$CONTAINER_NAME")

if [ "$OWNER" != "rollback-demo" ]; then
    reject_deployment "Unauthorized container"
fi

PREVIOUS_VERSION=$(docker inspect \
    --format '{{index .Config.Labels "sentinel.version"}}' \
    "$CONTAINER_NAME")

PREVIOUS_IMAGE_ID=$(docker inspect \
    --format '{{.Image}}' \
    "$CONTAINER_NAME")

if [[ ! "$PREVIOUS_VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    reject_deployment "Invalid previous version"
fi

TARGET_IMAGE="${IMAGE_NAME}:${TARGET_VERSION}"

if ! TARGET_IMAGE_ID=$(docker image inspect \
    --format '{{.Id}}' "$TARGET_IMAGE"); then

    reject_deployment "Target image not found"
fi

echo "Previous version: $PREVIOUS_VERSION"
echo "Target version: $TARGET_VERSION"
echo "Previous image ID: $PREVIOUS_IMAGE_ID"

echo
echo "Verifying current stable deployment..."

if ! "$SCRIPT_DIR/health_check.sh" "$PREVIOUS_VERSION"; then
    reject_deployment "Current deployment is unhealthy"
fi

# Deploy an exact image rather than a mutable tag
deploy_image() {
    local image_id="$1"
    local version="$2"
    local owner

    if ! docker image inspect \
        "$image_id" > /dev/null 2>&1; then
        return 1
    fi

    if docker container inspect \
        "$CONTAINER_NAME" > /dev/null 2>&1; then

        owner=$(docker inspect \
            --format '{{index .Config.Labels "sentinel.component"}}' \
            "$CONTAINER_NAME") || return 1

        if [ "$owner" != "rollback-demo" ]; then
            echo "ERROR: Unauthorized container"
            return 1
        fi

        docker rm -f "$CONTAINER_NAME" \
            > /dev/null || return 1
    fi

    docker run -d \
        --name "$CONTAINER_NAME" \
        --label sentinel.component=rollback-demo \
        --label sentinel.version="$version" \
        --memory=128m \
        --cpus=0.5 \
        -p "127.0.0.1:8001:8001" \
        "$image_id" || return 1
}

verify_image() {
    local expected_id="$1"
    local actual_id

    actual_id=$(docker inspect \
        --format '{{.Image}}' \
        "$CONTAINER_NAME") || return 1

    [ "$actual_id" = "$expected_id" ]
}

# Deploy target release
echo
echo "Deploying target version $TARGET_VERSION..."

if deploy_image "$TARGET_IMAGE_ID" "$TARGET_VERSION" && \
   "$SCRIPT_DIR/health_check.sh" "$TARGET_VERSION" && \
   verify_image "$TARGET_IMAGE_ID"; then

    echo "========================================"
    echo "DEPLOYMENT SUCCESSFUL"
    echo "Active version: $TARGET_VERSION"
    echo "Rollback required: NO"
    echo "========================================"

    generate_report \
        "DEPLOYMENT_SUCCESS" \
        "$TARGET_VERSION" 0 || exit 3

    exit 0
fi

# Trigger automatic rollback
echo
echo "========================================"
echo "DEPLOYMENT FAILED"
echo "AUTOMATIC ROLLBACK TRIGGERED"
echo "Restoring version: $PREVIOUS_VERSION"
echo "========================================"

ROLLBACK_START=$SECONDS

if deploy_image "$PREVIOUS_IMAGE_ID" "$PREVIOUS_VERSION" && \
   "$SCRIPT_DIR/health_check.sh" "$PREVIOUS_VERSION" && \
   verify_image "$PREVIOUS_IMAGE_ID"; then

    echo "========================================"
    echo "AUTOMATIC ROLLBACK SUCCESSFUL"
    echo "Failed version: $TARGET_VERSION"
    echo "Restored version: $PREVIOUS_VERSION"
    echo "Application status: HEALTHY"
    echo "Rollback duration: $((SECONDS - ROLLBACK_START))s"
    echo "Total duration: $((SECONDS - START_TIME))s"
    echo "========================================"

    generate_report \
        "ROLLBACK_SUCCESS" \
        "$PREVIOUS_VERSION" 1 || true

    exit 1
fi

echo "========================================"
echo "AUTOMATIC ROLLBACK FAILED"
echo "Manual intervention required"
echo "========================================"

generate_report \
    "ROLLBACK_FAILED" \
    "unknown" 2 || true

exit 2
