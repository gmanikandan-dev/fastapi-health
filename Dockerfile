# Multi-stage build:
# 1) builder installs Python packages into a virtualenv
# 2) runtime copies only that virtualenv + app code
# Result: smaller image, fewer tools in production, faster rebuilds when only app code changes.

FROM python:3.12-slim AS builder

WORKDIR /build

# Copy dependency files first so Docker can cache this layer
# when only application code changes later.
COPY requirements.txt .

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt


FROM python:3.12-slim AS runtime

# Do not run the API as root. If the process is compromised,
# the attacker has fewer privileges inside the container.
RUN useradd --create-home --shell /usr/sbin/nologin appuser

WORKDIR /app

COPY --from=builder /opt/venv /opt/venv
COPY app ./app
COPY mcp_server ./mcp_server

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

USER appuser

EXPOSE 8000

# Docker / orchestrators use this to know if the container is healthy.
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
