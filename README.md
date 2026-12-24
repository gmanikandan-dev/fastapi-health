# FastAPI Health API

A tiny Python service used to learn Docker and CI/CD for interviews.

The only endpoint is:

```http
GET /health
```

Response:

```json
{"ok": true}
```

## Project layout

```text
fastapi-health/
  app/main.py              # FastAPI app
  tests/test_health.py     # API test
  requirements.txt         # runtime dependencies
  requirements-dev.txt     # test dependencies
  Dockerfile               # how the app is packaged
  docker-compose.yml       # local container run
  .github/workflows/ci.yml # CI/CD pipeline
```

## 1. Run locally (no Docker)

```bash
cd fastapi-health
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
pytest -q
uvicorn app.main:app --reload --port 8000
```

Then open [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health).

## 2. Docker basics

Install Docker first if `docker` is not found.

Build the image:

```bash
docker build -t fastapi-health:local .
```

Run a container from that image:

```bash
docker run --rm -p 8000:8000 fastapi-health:local
```

Or use Compose:

```bash
docker compose up --build
```

Useful inspection commands:

```bash
docker images
docker ps
docker logs <container_id>
docker exec -it <container_id> sh
docker compose down
```

### What to study in the Dockerfile

1. **Base image**: `python:3.12-slim` is smaller than the full Python image.
2. **Layer caching**: `requirements.txt` is copied before app code, so dependency install is reused when only code changes.
3. **Multi-stage build**: the builder stage installs packages; the runtime stage keeps only what is needed to run.
4. **Non-root user**: the process runs as `appuser`.
5. **HEALTHCHECK**: Docker can mark the container healthy only if `/health` responds.
6. **`.dockerignore`**: tests and local files stay out of the image.

Interview questions:

- What is the difference between an image and a container?
- Why copy `requirements.txt` before the rest of the source?
- Why use a multi-stage build?
- Why should a container process avoid running as root?
- What does `-p 8000:8000` mean?

## 3. CI/CD basics

GitHub Actions workflow: `.github/workflows/ci.yml`

Pipeline:

1. **CI / Test**: install dependencies and run `pytest`.
2. **CI / Docker build**: build the image only if tests pass.
3. **CD / Publish**: on `main`, push the image to GitHub Container Registry (`ghcr.io`).

```text
push / pull request
        |
        v
     pytest
        |
        v
  docker build
        |
        v
 publish image (main only)
```

Interview questions:

- What is the difference between CI and CD?
- Why run tests before building or publishing an image?
- Why publish only from `main`?
- What is a container registry?
- Why tag an image with both `latest` and the git SHA?

## 4. Suggested learning path

1. Run the API locally and hit `/health`.
2. Read `app/main.py` and `tests/test_health.py`.
3. Read the Dockerfile line by line.
4. Build and run the container.
5. Break the health test on purpose and watch CI fail.
6. Fix it, push to `main`, and confirm the image is published.
7. Pull the published image and run it.

```bash
docker pull ghcr.io/<your-user>/fastapi-health:latest
docker run --rm -p 8000:8000 ghcr.io/<your-user>/fastapi-health:latest
```
