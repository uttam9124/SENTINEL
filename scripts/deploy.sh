#!/usr/bin/env bash

set -euo pipefail

CONTAINER_NAME="sentinel-rollback-app"
IMAGE_NAME="sentinel-rollback"
HOST_PORT=8001
CONTAINER_PORT=8001

VERSION="${1:-}"

if [[ ! "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    echo "Usage: $0 <version>"
    echo "Example: $0 1.0.0"
    exit 1
fi

TARGET_IMAGE="${IMAGE_NAME}:${VERSION}"

echo "========================================"
echo "    SENTINEL DEPLOYMENT AUTOMATION"
echo "========================================"
echo "Deployment version: $VERSION"
echo "Docker image: $TARGET_IMAGE"

if ! docker image inspect "$TARGET_IMAGE" > /dev/null 2>&1; then
    echo "ERROR: Docker image not found"
    exit 1
fi

echo "Docker image verified"

if docker container inspect "$CONTAINER_NAME" > /dev/null 2>&1; then

    OWNER=$(docker inspect \
        --format '{{index .Config.Labels "sentinel.component"}}' \
        "$CONTAINER_NAME")

    if [ "$OWNER" != "rollback-demo" ]; then
        echo "ERROR: Container is not managed by this script"
        exit 1
    fi

    PREVIOUS_IMAGE=$(docker inspect \
        --format '{{.Config.Image}}' \
        "$CONTAINER_NAME")

    echo "Previous image: $PREVIOUS_IMAGE"
    echo "Removing previous deployment..."

    docker rm -f "$CONTAINER_NAME" > /dev/null
fi

echo "Deploying version $VERSION..."

docker run -d \
    --name "$CONTAINER_NAME" \
    --label sentinel.component=rollback-demo \
    --label sentinel.version="$VERSION" \
    --memory=128m \
    --cpus=0.5 \
    -p "127.0.0.1:${HOST_PORT}:${CONTAINER_PORT}" \
    "$TARGET_IMAGE"

echo "========================================"
echo "CONTAINER DEPLOYED"
echo "Version: $VERSION"
echo "Container: $CONTAINER_NAME"
echo "URL: http://127.0.0.1:${HOST_PORT}"
echo "Health verification: PENDING"
echo "========================================"
