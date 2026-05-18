# ── dev target ────────────────────────────────────────────────────────────────
# Fast iteration: uv base image, system Python, source baked in.
# Used by compose.yaml (docker compose up --watch).
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim AS dev

WORKDIR /app

ENV UV_SYSTEM_PYTHON=1
ENV UV_COMPILE_BYTECODE=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN --mount=type=cache,target=/root/.cache/uv \
    uv pip install -r requirements.txt

COPY app.py parser.py ./
COPY templates/ templates/

ENV TF_ROOT=/data
EXPOSE 5000
VOLUME ["/data"]

HEALTHCHECK --interval=10s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:5000/health')" || exit 1

CMD ["python", "app.py"]

# ── prod builder ───────────────────────────────────────────────────────────────
# Alpine + uv binary: compiles extensions against musl so they run in prod stage.
FROM python:3.12-alpine AS builder

COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv

WORKDIR /app

ENV UV_COMPILE_BYTECODE=1
ENV UV_PYTHON_DOWNLOADS=0

RUN uv venv /app/.venv
ENV VIRTUAL_ENV=/app/.venv

RUN apk add --no-cache gcc musl-dev

COPY requirements.txt .
RUN --mount=type=cache,target=/root/.cache/uv \
    uv pip install -r requirements.txt

# ── prod final ────────────────────────────────────────────────────────────────
# Minimal runtime: no uv binary, ~150 MB smaller than dev.
FROM python:3.12-alpine AS prod

WORKDIR /app

ENV PATH="/app/.venv/bin:$PATH"
ENV TF_ROOT=/data
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY --from=builder /app/.venv /app/.venv
COPY app.py parser.py ./
COPY templates/ templates/

EXPOSE 5000
VOLUME ["/data"]

HEALTHCHECK --interval=10s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:5000/health')" || exit 1

CMD ["python", "app.py"]
