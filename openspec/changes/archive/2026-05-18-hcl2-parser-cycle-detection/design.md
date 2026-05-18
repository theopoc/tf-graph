## Context

`parser.py` drives all graph data. Its regex approach (`RE_BACKEND_KEY`, `RE_REMOTE_STATE_BLOCK`) works for the common S3 case but fails on: multiline backend blocks with comments, non-S3 backends, and `${var.X}` key interpolations. The expand hack guesses 4 env suffixes — wrong guesses produce phantom edges. There is no cycle check; Terraform itself only catches cycles at `init` time.

## Goals / Non-Goals

**Goals:**
- Parse backend key and `terraform_remote_state` blocks using `python-hcl2` (proper AST, not regex)
- Support S3 (`key`), GCS (`prefix`), AzureRM (`key`) backends
- Detect cycles in the dependency graph and return them in the API response
- Show cycle edges as red links + list cycles in sidebar

**Non-Goals:**
- Resolve Terraform variable values at runtime (variable files, workspaces, remote vars)
- Support HCL1 (`.tf` files pre-Terraform 0.12)
- Replace D3 force graph with a different renderer

## Decisions

### D1: python-hcl2 over pyhcl or manual parser
`python-hcl2` targets HCL2 (Terraform ≥ 0.12), is actively maintained, and returns a Python dict — no custom AST walk needed. `pyhcl` targets HCL1. Rolling a parser is high risk for edge cases.

**Alternative:** call `terraform providers` or `terraform graph` — requires Terraform binary in the container, adds 400 MB, slow (runs init), non-starter.

### D2: Tarjan SCC for cycle detection
Tarjan's strongly-connected-components runs in O(V+E) and returns each SCC as a list of nodes. SCCs with size > 1 are cycles. Simple DFS-based cycle detection also works but returns one cycle path — Tarjan returns all cycles, better for a graph tool.

**Alternative:** Johnson's algorithm for all simple cycles — overkill; terraform graphs are sparse and rarely have more than one cycle.

### D3: Unresolvable `${var.X}` keys → log and skip
Instead of guessing 4 env suffixes, log a warning with the unresolved key and drop the edge. False negatives (missing an edge) are better than false positives (phantom edges that confuse engineers).

### D4: `/api/graph` response — new `cycles` field, no breaking change
Add `"cycles": [[node_id, ...], ...]` at response top level. Empty list when no cycles. Existing consumers of `nodes`/`links`/`groups`/`stats` are unaffected.

## Risks / Trade-offs

- **python-hcl2 parse errors on malformed HCL** → catch per-file, log, continue. Mirrors current `read_text` error handling.
- **HCL2 dict structure varies** — `terraform {}` block can be a list of dicts or a single dict depending on version. → Normalize with a helper that coerces to list.
- **Large repos with many files** — `python-hcl2` is slower than regex per file. Acceptable: graph is already O(files), no streaming requirement.
- **GCS `prefix` ≠ S3 `key`** — GCS uses `prefix` as the state object prefix, not a full path. Normalize identically to S3 `key` (strip `env:/` prefix). Minor: GCS state objects live at `<prefix>/default.tfstate`, not `<prefix>` itself. For dedup purposes the prefix is the canonical ID.

## Migration Plan

1. Add `python-hcl2` to `requirements.txt`, rebuild Docker image
2. Swap `parser.py` implementation; keep function signature `build_graph(filter_str, tf_root) -> dict` identical
3. Test against existing terraform root; compare node/edge counts before and after
4. Deploy — zero downtime, stateless service

Rollback: revert `parser.py` to regex version (kept in git).
