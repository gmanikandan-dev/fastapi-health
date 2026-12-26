# FastAPI Health API

A tiny Python service used to learn Docker, GitHub Actions, and CI/CD for interviews.

The only endpoint is:

```http
GET /health
```

Response:

```json
{"ok": true}
```

Local AWS is provided by [Floci](https://floci.io/), a free local cloud emulator. No real AWS account is needed.

## Project layout

```text
fastapi-health/
  app/main.py                 # FastAPI app
  tests/test_health.py        # API test
  Dockerfile                  # how the app is packaged
  docker-compose.yml          # API + local Floci AWS
  scripts/local-pipeline.sh   # laptop CI/CD practice
  .github/workflows/ci.yml    # GitHub Actions pipeline
```

## 1. Run locally (no Docker)

```bash
cd /home/manig/Documents/git-project/fastapi-health
source .venv/bin/activate
pip install -r requirements-dev.txt
pytest -q
uvicorn app.main:app --reload --port 8000
```

Then open [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health).

## 2. Docker basics

```bash
docker build -t fastapi-health:local .
docker run --rm -p 8000:8000 fastapi-health:local
```

Or only the API service:

```bash
docker compose up --build api
```

## 3. GitHub Actions and CI/CD

### What CI and CD mean

- **CI (Continuous Integration):** on every push, install deps, run tests, build the image.
- **CD (Continuous Delivery/Deployment):** after CI passes, publish the image and run it.

This repo uses Floci as a fake AWS account, so CD can push to **ECR** (Elastic Container Registry) on your laptop and in GitHub Actions.

```text
push / pull request
        |
        v
   CI: pytest
        |
        v
   CI: docker build
        |
        v
   CD: start Floci (local AWS on :4566)
        |
        v
   CD: create ECR repo, docker login, docker push
        |
        v
   CD: docker pull, run container, curl /health
```

### Dummy AWS credentials

Floci accepts any dummy keys:

```bash
export AWS_ACCESS_KEY_ID=test
export AWS_SECRET_ACCESS_KEY=test
export AWS_DEFAULT_REGION=us-east-1
export AWS_ENDPOINT_URL=http://localhost:4566
```

`--endpoint-url http://localhost:4566` is what redirects AWS CLI calls from real AWS to Floci.

### Step-by-step local CI/CD

If Docker says permission denied:

```bash
newgrp docker
```

Install Python tools:

```bash
cd /home/manig/Documents/git-project/fastapi-health
source .venv/bin/activate
pip install -r requirements-dev.txt
```

**CI step 1 — test**

```bash
pytest -q
```

**CI step 2 — build**

```bash
docker build -t fastapi-health:local .
```

**Start local AWS**

```bash
docker compose up -d floci
curl http://127.0.0.1:4566/_floci/health
aws --endpoint-url http://localhost:4566 sts get-caller-identity
```

You should see account `000000000000`. That is Floci, not real AWS.

**CD step 1 — create a registry repository**

```bash
aws --endpoint-url http://localhost:4566 ecr create-repository --repository-name fastapi-health
aws --endpoint-url http://localhost:4566 ecr describe-repositories --repository-names fastapi-health
```

On this machine the repository URI looks like:

```text
localhost:4566/000000000000/us-east-1/fastapi-health
```

**CD step 2 — log in and push**

```bash
aws --endpoint-url http://localhost:4566 ecr get-login-password \
  | docker login --username AWS --password-stdin localhost:4566

docker tag fastapi-health:local localhost:4566/000000000000/us-east-1/fastapi-health:local
docker push localhost:4566/000000000000/us-east-1/fastapi-health:local
aws --endpoint-url http://localhost:4566 ecr list-images --repository-name fastapi-health
```

**CD step 3 — deploy from the registry**

```bash
docker rm -f fastapi-health-from-ecr
docker pull localhost:4566/000000000000/us-east-1/fastapi-health:local
docker run -d --name fastapi-health-from-ecr -p 8000:8000 \
  localhost:4566/000000000000/us-east-1/fastapi-health:local
curl http://127.0.0.1:8000/health 
```

**Or run the whole pipeline with one script**

```bash
./scripts/local-pipeline.sh
```

Stop the practice stack:

```bash
docker rm -f fastapi-health-from-ecr
docker compose down
```

### GitHub Actions workflow

File: `.github/workflows/ci.yml`

| Job | What it proves |
|---|---|
| `CI - Test` | code works |
| `CI - Build image` | Dockerfile builds |
| `CD - Push to Floci ECR and run` | image can be published and started |

The workflow file does nothing until this repo is pushed to GitHub. Until then, use `./scripts/local-pipeline.sh`. That script is the same pipeline.

To run it on GitHub later:

```bash
git add .
git commit -m "Add Floci CI/CD pipeline"
git remote add origin git@github.com:<your-user>/fastapi-health.git
git push -u origin main
```

Then open the repo **Actions** tab.

### Interview questions

- What is the difference between CI and CD?
- Why run tests before building or publishing an image?
- What is a container registry? How is ECR different from GHCR?
- Why tag an image with both `latest` and the git SHA?
- Why use dummy AWS keys and `--endpoint-url` with Floci?
- Why does Floci need `/var/run/docker.sock` for ECR?
- What does `needs:` do in GitHub Actions?
- Why should CD pull the image from the registry instead of reusing the local build?

## 4. Suggested learning path

1. Hit `/health` locally.
2. Build and run the Docker image.
3. Start Floci and call `sts get-caller-identity`.
4. Push the image to local ECR by hand.
5. Run `./scripts/local-pipeline.sh`.
6. Break `tests/test_health.py` and watch the pipeline fail.
7. Read `.github/workflows/ci.yml` job by job.
8. Push to GitHub and watch the Actions tab.
