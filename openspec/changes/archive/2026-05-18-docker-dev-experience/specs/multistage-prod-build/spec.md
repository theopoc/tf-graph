## ADDED Requirements

### Requirement: Dockerfile defines a prod target with no uv binary
The system SHALL define a `prod` build target in the Dockerfile that uses a plain `python:3.12-slim` base image with no uv toolchain present in the final layer.

#### Scenario: Production image built without uv
- **WHEN** `docker build --target prod .` is run
- **THEN** the resulting image does not contain the `uv` or `uvx` binaries

#### Scenario: Production image is smaller than dev image
- **WHEN** both `dev` and `prod` images are built
- **THEN** the `prod` image is at least 100 MB smaller than the `dev` image

### Requirement: Prod image runs the application via venv Python
The system SHALL install all dependencies into a virtual environment in the builder stage and copy that venv to the final prod stage, with `/app/.venv/bin` on `PATH`.

#### Scenario: Application starts from prod image
- **WHEN** `docker run --rm -p 5000:5000 -v /some/tf:/data <prod-image>` is run
- **THEN** the Flask application starts and `/health` returns `{"status": "ok"}`

#### Scenario: python-hcl2 is importable in prod image
- **WHEN** the prod image is run
- **THEN** `import hcl2` succeeds (dependency correctly copied from builder venv)

### Requirement: Dockerfile defines a dev target for local development
The system SHALL define a `dev` build target that keeps the uv base image and installs packages into the system Python, suitable for use with compose watch.

#### Scenario: Dev target builds successfully
- **WHEN** `docker build --target dev .` is run
- **THEN** the image builds and the application runs with `python app.py`

#### Scenario: compose.yaml uses dev target by default
- **WHEN** `docker compose up` is run without specifying a target
- **THEN** the container is built from the `dev` target
