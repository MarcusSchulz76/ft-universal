#!/usr/bin/env bash

set -euo pipefail

docker buildx build \
    --platform linux/arm64 \
    -f Dockerfile.base \
    -t registry.home.lenninge.de/fischertechnik-base:latest \
    --push .