#!/usr/bin/env bash
# Local CI/CD practice with Floci (https://floci.io/):
# 1) test  2) build image  3) start Floci  4) push to local ECR  5) pull and run
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

IMAGE_NAME="fastapi-health"
ECR_REPOSITORY="fastapi-health"
CONTAINER_NAME="fastapi-health-from-ecr"
IMAGE_TAG="${IMAGE_TAG:-local}"
AWS_ENDPOINT_URL="${AWS_ENDPOINT_URL:-http://localhost:4566}"

export AWS_ACCESS_KEY_ID="${AWS_ACCESS_KEY_ID:-test}"
export AWS_SECRET_ACCESS_KEY="${AWS_SECRET_ACCESS_KEY:-test}"
export AWS_DEFAULT_REGION="${AWS_DEFAULT_REGION:-us-east-1}"
export AWS_ENDPOINT_URL

require_command() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "Missing command: $1"
    exit 1
  fi
}

aws_local() {
  aws --endpoint-url "$AWS_ENDPOINT_URL" "$@"
}

echo "==> Checking tools"
require_command docker
require_command curl
if command -v aws >/dev/null 2>&1; then
  AWS_BIN="aws"
elif [[ -x "$ROOT_DIR/.venv/bin/aws" ]]; then
  AWS_BIN="$ROOT_DIR/.venv/bin/aws"
else
  echo "AWS CLI not found. Install it with: pip install awscli"
  exit 1
fi

aws() {
  "$AWS_BIN" "$@"
}

if ! docker info >/dev/null 2>&1; then
  echo "Docker is not reachable. Run: newgrp docker"
  exit 1
fi

echo "==> CI: run tests"
if [[ -x "$ROOT_DIR/.venv/bin/pytest" ]]; then
  "$ROOT_DIR/.venv/bin/pytest" -q
else
  require_command pytest
  pytest -q
fi

echo "==> CI: build Docker image"
docker build -t "$IMAGE_NAME:$IMAGE_TAG" .

echo "==> Start local AWS with Floci"
docker compose up -d floci

echo "==> Wait for Floci"
for _ in $(seq 1 30); do
  if curl -fsS "$AWS_ENDPOINT_URL/_floci/health" >/dev/null 2>&1 \
    && aws_local sts get-caller-identity >/dev/null 2>&1; then
    echo "Floci is ready at $AWS_ENDPOINT_URL"
    break
  fi
  sleep 2
done
aws_local sts get-caller-identity >/dev/null

echo "==> CD: create local ECR repository"
for _ in $(seq 1 15); do
  if aws_local ecr describe-repositories --repository-names "$ECR_REPOSITORY" >/dev/null 2>&1; then
    break
  fi
  if aws_local ecr create-repository --repository-name "$ECR_REPOSITORY" >/dev/null 2>&1; then
    break
  fi
  sleep 2
done
aws_local ecr describe-repositories --repository-names "$ECR_REPOSITORY" >/dev/null

REPOSITORY_URI="$(aws_local ecr describe-repositories \
  --repository-names "$ECR_REPOSITORY" \
  --query 'repositories[0].repositoryUri' \
  --output text)"
REGISTRY_HOST="${REPOSITORY_URI%%/*}"

echo "==> Login to local ECR: $REGISTRY_HOST"
aws_local ecr get-login-password \
  | docker login --username AWS --password-stdin "$REGISTRY_HOST"

echo "==> Push image to local ECR"
docker tag "$IMAGE_NAME:$IMAGE_TAG" "$REPOSITORY_URI:$IMAGE_TAG"
docker push "$REPOSITORY_URI:$IMAGE_TAG"
aws_local ecr list-images --repository-name "$ECR_REPOSITORY"

echo "==> Pull image back from ECR and run it"
docker rm -f "$CONTAINER_NAME" >/dev/null 2>&1 || true
docker pull "$REPOSITORY_URI:$IMAGE_TAG"
docker run -d --name "$CONTAINER_NAME" -p 8000:8000 "$REPOSITORY_URI:$IMAGE_TAG"

echo "==> Verify /health"
for _ in $(seq 1 20); do
  if curl -fsS http://127.0.0.1:8000/health; then
    echo
    echo "Local CI/CD pipeline succeeded."
    echo "API:    http://127.0.0.1:8000/health"
    echo "Floci:  $AWS_ENDPOINT_URL"
    echo "Image:  $REPOSITORY_URI:$IMAGE_TAG"
    exit 0
  fi
  sleep 1
done

echo "Health check failed"
docker logs "$CONTAINER_NAME"
exit 1
