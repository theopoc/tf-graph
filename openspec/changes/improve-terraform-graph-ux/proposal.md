## Why

The current interface renders a useful dependency graph, but at real project scale it is hard to answer operational questions quickly: "what blocks this stack?", "what depends on it?", "where are cycles?", and "which groups matter?". The app already parses multi-stack Terraform dependencies efficiently in Python; the next improvement should make large graphs easier to navigate without adding heavy frontend complexity.

## What Changes

- Add a scannable graph command surface for local search, server-side stack filtering, layout controls, and cycle focus.
- Add a node contextual menu with dependency direction actions: "Depends on", "Used by", and "Neighbors".
- Add a searchable stack list that gives users a stable textual way to select stacks when the graph is dense.
- Improve node detail so selected stacks show inbound, outbound, and cycle status with clickable neighbor rows.
- Add summary metrics for nodes, edges, groups, cycles, selected filters, and cache/build state.
- Add graph layout controls for fit, reset, pause/resume simulation, and dependency-depth expansion.
- Add empty, loading, and error states that explain what happened and how to recover.
- Keep implementation in the existing Flask + D3 template unless complexity forces extraction.
- Preserve current `/api/graph` contract where possible; add small fields only when needed for UI state.

## Capabilities

### New Capabilities
- `graph-navigation`: UI behavior for finding stacks, opening node actions, selecting nodes, traversing dependencies, and controlling graph focus.
- `graph-status-feedback`: UI behavior for loading, empty, cache, parse-error, and summary states.
- `large-graph-usability`: performance and interaction requirements for real Terraform graphs with hundreds of stacks and edges.

### Modified Capabilities
- `cycle-detection`: expose cycles as first-class navigation targets, not only red edges and a sidebar list.

## Impact

- `src/tf_graph/templates/index.html`: primary UI, D3 interaction model, controls, state rendering.
- `src/tf_graph/app.py`: possible status/API response additions for build/cache metadata.
- `src/tf_graph/parser.py`: possible derived graph metadata such as inbound/outbound counts or cycle membership.
- Tests or lightweight fixtures may be needed for graph metadata and UI API contracts.
