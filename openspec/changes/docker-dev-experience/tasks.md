## 1. Dockerfile — Multi-stage

- [x] 1.1 Rename existing single-stage block to `dev` target (add `AS dev` to the FROM line, keep current behavior)
- [x] 1.2 Add `prod` builder stage: `FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim AS builder`, create `/app/.venv`, install requirements with `UV_COMPILE_BYTECODE=1`
- [x] 1.3 Add `prod` final stage: `FROM python:3.12-slim AS prod`, copy `/app/.venv` from builder, copy `app.py parser.py templates/`, set `ENV PATH="/app/.venv/bin:$PATH"`, keep HEALTHCHECK and CMD

## 2. compose.yaml

- [x] 2.1 Rename `docker-compose.yml` to `compose.yaml`
- [x] 2.2 Set `build.target: dev` in the service definition
- [x] 2.3 Replace hardcoded host TF path with `${TF_ROOT_HOST}` in the volume mount
- [x] 2.4 Add `develop.watch` block: `sync+restart` on `app.py`, `parser.py`, `templates/`; `rebuild` on `requirements.txt`

## 3. Environment Config

- [x] 3.1 Create `.env.sample` with `TF_ROOT_HOST=` placeholder and a comment explaining the expected path
- [x] 3.2 Add `.env` to `.gitignore` (verify it's not already there)

## 4. Verification

- [x] 4.1 Run `docker build --target dev .` — verify build succeeds
- [x] 4.2 Run `docker build --target prod .` — verify build succeeds and image is smaller than dev
- [x] 4.3 Run `docker run --rm -p 5000:5000 -e TF_ROOT=/data <prod-image>` — verify `/health` returns 200
- [x] 4.4 Run `docker compose up --watch` with a valid `.env` — verify app starts on port 5000
- [x] 4.5 Modify `app.py` while compose watch is running — verify container restarts and change is live
