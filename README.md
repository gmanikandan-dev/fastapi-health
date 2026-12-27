# FastAPI Health API

A tiny Python service used to learn Docker, GitHub Actions, CI/CD, and MCP for interviews.

HTTP endpoints:

```http
GET  /health
GET  /orders
GET  /orders/{order_id}
POST /orders
```

`GET /health` still returns:

```json
{"ok": true}
```

Local AWS is provided by [Floci](https://floci.io/), a free local cloud emulator. No real AWS account is needed.

MCP lets Cursor or Claude call this API through tools, resources, and prompts. You do **not** need a Claude directory draft app for this local setup.

## Project layout

```text
fastapi-health/
  app/main.py                 # FastAPI app
  mcp_server/                 # MCP adapter over the HTTP API
  tests/                      # API and MCP tests
  Dockerfile                  # how the app is packaged
  docker-compose.yml          # API + MCP + local Floci AWS
  scripts/local-pipeline.sh   # laptop CI/CD practice
  .github/workflows/ci.yml    # GitHub Actions pipeline
  .cursor/mcp.json            # Cursor MCP config
```

## 1. Run locally (no Docker)

```bash
cd /home/manig/Documents/git-project/fastapi-health
uv venv --python 3.12 .venv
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

## 4. MCP for Claude and Cursor

MCP is an adapter. Claude does not call `/health` directly. It calls the MCP tool `check_health`, and that tool calls the FastAPI endpoint.

```text
Cursor / Claude
      |
      |  MCP tools, resources, prompts
      v
 mcp_server
      |
      |  HTTP
      v
 FastAPI  /health  /orders
```

This server exposes:

| Kind | Name | Maps to |
|---|---|---|
| Tool | `check_health` | `GET /health` |
| Tool | `list_orders` | `GET /orders` |
| Tool | `get_order` | `GET /orders/{id}` |
| Tool | `create_order` | `POST /orders` |
| Resource | `health://status` | current health JSON |
| Resource | `orders://list` | current orders JSON |
| Prompt | `diagnose_health` | user-selected health workflow |
| Prompt | `review_orders` | user-selected order review |

Read tools are separate from the write tool `create_order`. That split is the B2B interview point.

### Local stdio setup

Python 3.12 is required for the MCP SDK.

```bash
cd /home/manig/Documents/git-project/fastapi-health
uv venv --python 3.12 .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
pytest -q
```

Start the API first. The MCP server calls it over HTTP.

```bash
uvicorn app.main:app --port 8000
```

In another terminal, confirm MCP tests pass, then connect Cursor.

Cursor config is already in `.cursor/mcp.json`. Reload Cursor, then ask:

```text
Use the fastapi-health MCP server and check whether the API is healthy.
```

Claude Desktop uses the same stdio command in `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "fastapi-health": {
      "command": "/home/manig/Documents/git-project/fastapi-health/.venv/bin/python",
      "args": ["-m", "mcp_server"],
      "env": {
        "API_BASE_URL": "http://127.0.0.1:8000",
        "PYTHONPATH": "/home/manig/Documents/git-project/fastapi-health"
      }
    }
  }
}
```

Fully quit and reopen Claude Desktop after editing that file. No Claude draft app is required.

### Remote HTTP setup

This is the B2B shape: a URL instead of a local process.

```bash
# terminal 1
uvicorn app.main:app --port 8000

# terminal 2
MCP_API_KEY=dev-mcp-key python -m mcp_server --http
```

The MCP endpoint is `http://127.0.0.1:8001/mcp`.

If `MCP_API_KEY` is set, clients must send:

```http
Authorization: Bearer dev-mcp-key
```

Or with Compose:

```bash
docker compose up --build api mcp
```

Claude.ai custom connectors need a public HTTPS URL on port 443. Localhost HTTP is for Cursor and local practice. A Claude directory draft is only needed later if you want a public listing.

OAuth is the next B2B auth step after API keys. It needs an identity provider and is not required for this local lab.

### Interview questions

- What is the difference between an MCP tool, resource, and prompt?
- Why keep FastAPI and MCP as separate layers?
- Why split `list_orders` and `create_order` into two tools?
- What is the difference between stdio and Streamable HTTP?
- Why does Claude.ai need a public HTTPS MCP URL?
- When do you need a Claude directory draft?

## 5. Suggested learning path

1. Hit `/health` locally.
2. Build and run the Docker image.
3. Start Floci and call `sts get-caller-identity`.
4. Push the image to local ECR by hand.
5. Run `./scripts/local-pipeline.sh`.
6. Break `tests/test_health.py` and watch the pipeline fail.
7. Read `.github/workflows/ci.yml` job by job.
8. Push to GitHub and watch the Actions tab.
9. Create an order with `POST /orders`.
10. Run MCP tests, start the API, and call `check_health` from Cursor.
11. Start the HTTP MCP server and call it with the API key.

