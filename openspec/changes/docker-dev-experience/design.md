## Context

Current setup: single-stage Dockerfile based on `ghcr.io/astral-sh/uv:python3.12-bookworm-slim` (~350 MB), packages installed into system Python via `UV_SYSTEM_PYTHON=1`, no hot-reload, no compose watch. docker-compose.yml has a hardcoded absolute path tied to the developer's machine.

The project has no `pyproject.toml` or `uv.lock` — only `requirements.txt`. This constrains the uv multi-stage pattern to `uv pip install` rather than `uv sync`.

## Goals / Non-Goals

**Goals:**
- Multi-stage `prod` target: minimal image, no uv binary, plain `python:3.12-slim`
- Dev target: fast iteration with Flask auto-reload and compose watch file sync
- Portable compose file using `.env` for host TF path

**Non-Goals:**
- Migrate from `requirements.txt` to `pyproject.toml`/`uv.lock` (separate concern)
- Production orchestration (Kubernetes, ECS) — out of scope
- CI/CD pipeline changes

## Decisions

### D1: Dockerfile targets (`dev` + `prod`) in one file
Single `Dockerfile` with two named targets avoids maintaining separate files. `compose.yaml` sets `target: dev` for dev; production builds omit the target flag (defaults to last stage = `prod`).

**Alternative:** `Dockerfile` + `Dockerfile.prod` — two files is harder to keep in sync.

### D2: Dev target installs packages into system Python (no venv)
Dev target inherits `ghcr.io/astral-sh/uv:python3.12-bookworm-slim` and uses `UV_SYSTEM_PYTHON=1` (current behavior). Source code is synced by compose watch, not baked into image — so the layer cache stays warm for rapid restarts.

### D3: Prod target copies `.venv` from builder
Builder stage uses `ghcr.io/astral-sh/uv:python3.12-bookworm-slim`, creates `/app/.venv`, installs requirements. Final stage uses `python:3.12-slim` (no uv), copies `/app/.venv`, sets `PATH` to include venv bin. Saves ~200 MB.

The final CMD uses `python app.py` — since `/app/.venv/bin` is on PATH, `python` resolves to the venv Python.

### D4: compose watch `sync+restart` for `.py` files
Flask in prod mode (debug=False) has no file watcher. `sync+restart` action copies changed files into the container and restarts it — faster than `rebuild` but picks up code changes without a full image build. `rebuild` stays for `requirements.txt` only.

**Alternative:** enable Flask `--reload` in dev target CMD — possible but introduces Werkzeug reloader quirks in containers. `sync+restart` is explicit and predictable.

### D5: `.env` with `TF_ROOT_HOST` for host path
Replace hardcoded `/Users/theo.poccard/Documents/kolecto/platform-infra/terraform` with `${TF_ROOT_HOST}` in `compose.yaml`. Developer sets this in `.env`. `.env` stays out of git; `.env.example` documents it.

## Risks / Trade-offs

- **`sync+restart` restarts container** — ~1–2 s cold start for Flask. Acceptable for a dev tool.
- **Venv path in prod image** — `/app/.venv/bin/python` must be on PATH. If `CMD ["python", ...]` is used, PATH must include `/app/.venv/bin`. Set `ENV PATH="/app/.venv/bin:$PATH"` in prod stage.
- **`.venv` bytecode** — keep `UV_COMPILE_BYTECODE=1` in builder so `.pyc` files are pre-compiled; prod container starts faster.

## Migration Plan

1. Replace `Dockerfile` with multi-stage version (dev + prod targets)
2. Rename `docker-compose.yml` → `compose.yaml`; update for watch + env var
3. Create `.env.example`; add `.env` to `.gitignore`
4. Verify `docker compose up --watch` works locally
5. Verify `docker build --target prod .` produces a working image
