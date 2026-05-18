## Why

The current parser uses brittle regex against raw `.tf` text — it only handles S3 backends, guesses variable interpolations with 4 hardcoded env names, and silently misses any non-trivial HCL structure. Engineers can't trust the graph to be accurate. Cycle detection is absent, so circular `terraform_remote_state` dependencies (which cause `terraform init` failures) are invisible until someone hits them in CI.

## What Changes

- Replace `RE_BACKEND_KEY`, `RE_REMOTE_STATE_BLOCK`, `RE_KEY_LINE` regex with `python-hcl2` structured parse
- Support S3, GCS (`backend "gcs"`, `prefix` key), and AzureRM (`backend "azurerm"`, `key`) backends
- Remove the 4-hardcoded-env variable expansion hack; log unresolvable `${var.*}` keys instead of guessing
- Add cycle detection (DFS/Tarjan SCC) over the resolved edge set
- Expose cycles in `/api/graph` response as `"cycles": [[stack_a, stack_b, stack_a], ...]`
- Highlight cycle edges red and add a "Cycles" section to the sidebar

## Capabilities

### New Capabilities
- `hcl2-parsing`: Structured HCL2 parsing for backend key and remote_state extraction, replacing regex
- `cycle-detection`: Detect and surface circular remote_state dependency chains in graph API and UI

### Modified Capabilities

## Impact

- `parser.py`: full rewrite of parsing logic; API response schema gains `cycles` field
- `requirements.txt`: adds `python-hcl2`
- `templates/index.html`: sidebar + link styling for cycle visualization
- `/api/graph` response: **non-breaking** new field `cycles`; existing `nodes`/`links`/`groups`/`stats` unchanged
