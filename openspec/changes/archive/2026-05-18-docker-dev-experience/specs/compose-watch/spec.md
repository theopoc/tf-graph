## ADDED Requirements

### Requirement: Compose watch syncs Python source files to running container
The system SHALL configure `docker compose watch` to sync `app.py`, `parser.py`, and `templates/` into the running dev container and restart the container on each sync, without a full image rebuild.

#### Scenario: Code change triggers sync+restart
- **WHEN** a developer modifies `app.py` or `parser.py` while `docker compose up --watch` is running
- **THEN** the changed file is synced into the container and the container restarts automatically within ~5 seconds

#### Scenario: Template change triggers sync+restart
- **WHEN** a developer modifies any file under `templates/`
- **THEN** the template files are synced into the container and the container restarts

#### Scenario: requirements.txt change triggers rebuild
- **WHEN** a developer modifies `requirements.txt` while `docker compose up --watch` is running
- **THEN** the container image is rebuilt and the container is restarted with the updated dependencies

### Requirement: compose.yaml uses environment variable for host TF path
The system SHALL read the host Terraform directory path from a `TF_ROOT_HOST` environment variable (sourced from `.env`) rather than a hardcoded absolute path.

#### Scenario: Developer sets TF_ROOT_HOST in .env
- **WHEN** `.env` contains `TF_ROOT_HOST=/path/to/terraform`
- **THEN** `docker compose up` mounts that path to `/data` inside the container

#### Scenario: Missing TF_ROOT_HOST causes compose to fail with a clear error
- **WHEN** `.env` does not define `TF_ROOT_HOST`
- **THEN** `docker compose up` exits with a missing variable error (Docker Compose default behavior)

### Requirement: .env.example documents required variables
The repository SHALL include a `.env.example` file listing all required environment variables with placeholder values, and `.env` SHALL be listed in `.gitignore`.

#### Scenario: New developer clones repo
- **WHEN** a developer clones the repo and copies `.env.example` to `.env`
- **THEN** they have a complete template of all required variables to fill in before running `docker compose up`
