## ADDED Requirements

### Requirement: Parse backend key using HCL2
The system SHALL parse the backend block in each `.tf` file using `python-hcl2` and extract the canonical state key for S3 (`key`), GCS (`prefix`), and AzureRM (`key`) backends.

#### Scenario: S3 backend key extracted
- **WHEN** a `.tf` file contains `backend "s3" { key = "env:/prod/mystack/terraform.tfstate" }`
- **THEN** the stack is registered with normalized key `mystack/terraform.tfstate`

#### Scenario: GCS backend prefix extracted
- **WHEN** a `.tf` file contains `backend "gcs" { prefix = "mystack/prod" }`
- **THEN** the stack is registered with key `mystack/prod`

#### Scenario: AzureRM backend key extracted
- **WHEN** a `.tf` file contains `backend "azurerm" { key = "mystack.tfstate" }`
- **THEN** the stack is registered with key `mystack.tfstate`

#### Scenario: Malformed HCL file skipped
- **WHEN** a `.tf` file contains syntax errors that python-hcl2 cannot parse
- **THEN** the file is skipped with a warning log and parsing continues for remaining files

### Requirement: Parse terraform_remote_state using HCL2
The system SHALL parse `data "terraform_remote_state"` blocks using `python-hcl2` and extract the `key` (S3), `prefix` (GCS), or `key` (AzureRM) from the `config` block to resolve the dependency target stack.

#### Scenario: Remote state resolved to known stack
- **WHEN** a `terraform_remote_state` data source references a key matching a known stack
- **THEN** a directed edge is added from the referencing stack to the referenced stack

#### Scenario: Unresolvable variable key logged and skipped
- **WHEN** a `terraform_remote_state` config key contains `${var.X}` that cannot be resolved
- **THEN** a warning is logged with the raw key value and no edge is created (no guessing)

#### Scenario: Files in .terraform directory ignored
- **WHEN** scanning for `.tf` files
- **THEN** files under any `.terraform/` subdirectory are excluded
