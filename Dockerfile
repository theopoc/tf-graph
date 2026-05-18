# ── dev target ────────────────────────────────────────────────────────────────
# Fast iteration: uv base image, system Python, source installed in editable mode.
# Used by compose.yaml (docker compose up --watch).
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim AS dev

WORKDIR /app

ENV UV_COMPILE_BYTECODE=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PATH="/app/.venv/bin:$PATH"

# Layer 1: deps only (cached until pyproject.toml/uv.lock change)
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-install-project

# Layer 2: project source (invalidated on any source change)
COPY src/ ./src/
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked

ENV TF_ROOT=/data
EXPOSE 5000
VOLUME ["/data"]

HEALTHCHECK --interval=10s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:5000/health')" || exit 1

CMD ["tf-graph"]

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

# Layer 1: deps only
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-install-project --no-editable

# Layer 2: install project (bakes source into venv — no src/ needed in prod stage)
COPY src/ ./src/
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-editable

# ── prod final ────────────────────────────────────────────────────────────────
# Minimal runtime: no uv, no source tree — only the installed venv (~93 MB).
FROM python:3.12-alpine AS prod

WORKDIR /app

ENV PATH="/app/.venv/bin:$PATH"
ENV TF_ROOT=/data
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY --from=builder /app/.venv /app/.venv

EXPOSE 5000
VOLUME ["/data"]

HEALTHCHECK --interval=10s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:5000/health')" || exit 1

CMD ["tf-graph"]
