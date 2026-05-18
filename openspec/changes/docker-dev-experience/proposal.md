## Why

The current Dockerfile is a single-stage build using the uv base image (~350 MB in prod), and docker-compose.yml has a hardcoded absolute host path with no hot-reload support — every code change requires a manual container restart, and production ships the full uv toolchain unnecessarily.

## What Changes

- Split Dockerfile into `dev` and `prod` build targets using multi-stage build
  - `dev` target: single stage, source code mounted, Flask debug/reload enabled
  - `prod` target: builder stage installs deps into `.venv`, final stage is plain `python:3.12-slim` (~150 MB, no uv binary)
- Add `docker compose watch` config to `docker-compose.yml` for the dev target:
  - `sync` on `app.py`, `parser.py`, `templates/` → in-container file sync with Flask reload
  - `rebuild` on `requirements.txt` → full image rebuild on dep change
- Replace hardcoded host TF path with `TF_ROOT_HOST` env var (sourced from `.env`)
- Add `.env.example` documenting required vars; add `.env` to `.gitignore`
- Rename `docker-compose.yml` → `compose.yaml` (Docker Compose V2 convention)

## Capabilities

### New Capabilities
- `compose-watch`: Dev workflow with `docker compose watch` — auto-sync code changes, auto-rebuild on dep changes
- `multistage-prod-build`: Multi-stage Dockerfile producing a minimal production image without uv

### Modified Capabilities

## Impact

- `Dockerfile`: restructured into `dev` and `prod` targets
- `docker-compose.yml` → `compose.yaml`: adds watch config, replaces hardcoded path with env var
- New files: `.env.example`, update `.gitignore`
- No impact on `app.py`, `parser.py`, or `templates/`
- Production image size reduction: ~350 MB → ~150 MB
