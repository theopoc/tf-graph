## Context

The app is a Flask service with a single D3-powered HTML template. Backend parsing is already optimized for Terraform graphs through HCL2 parsing, parallel file parsing, cache files, and cycle detection. The current interface works for small graphs, but the reviewed real graph has 152 nodes, 322 edges, 11 groups, and 2 cycles, which makes canvas-only discovery hard.

Primary users are engineers investigating Terraform stack order, blast radius, and remote-state coupling. Their workflows are search-first and question-driven: find a stack, inspect direct dependencies, inspect dependents, isolate a group, find cycles, and return to full context.

## Goals / Non-Goals

**Goals:**
- Make dense Terraform graphs navigable without knowing D3 gestures.
- Provide text-first stack discovery alongside visual graph exploration.
- Keep large graph interaction responsive for hundreds of nodes and edges.
- Surface cache/build/empty/error states clearly.
- Preserve current Flask + D3 architecture unless a requirement cannot be met cleanly.

**Non-Goals:**
- Replace D3 with a new visualization framework.
- Add authentication, persistence, or user preferences.
- Build a full Terraform plan/apply workflow.
- Parse dependencies beyond current `terraform_remote_state` scope.

## Decisions

1. Keep one HTML template and vanilla D3 for this iteration.
   - Rationale: Current app has one page and no frontend build chain. Adding React/Vite would increase project surface before UX needs prove it.
   - Alternative considered: introduce a frontend framework. Rejected for now because the requested UX can be achieved with structured DOM panels and D3 state.

2. Add a stack list as a first-class navigation panel.
   - Rationale: For 150+ nodes, finding a stack in the graph is slower than selecting it from filtered text. The list also gives stable keyboard/mouse behavior when force layout changes.
   - Alternative considered: improve only graph labels. Rejected because labels overlap and cannot solve dense discovery alone.

3. Model graph focus as node-local actions.
   - Rationale: Global focus buttons force users to choose mode away from the node they are inspecting. A small contextual menu on node click keeps "Depends on", "Used by", and "Neighbors" near the target stack.
   - Alternative considered: keep global segmented mode buttons. Rejected because it consumes control space and separates action choice from node selection.

4. Derive UI metadata client-side unless backend data is needed for performance.
   - Rationale: The API already returns nodes, links, groups, cycles, and stats. Inbound/outbound maps and cycle membership can be computed once after fetch.
   - Alternative considered: add backend fields for every UI count. Rejected unless profiling shows client derivation costs matter.

5. Add simulation controls and conservative render defaults.
   - Rationale: Force simulation is useful but can make dense graphs feel unstable. Users need pause/resume, fit, and reset controls.
   - Alternative considered: fixed DAG layout. Rejected because dependency graph is not guaranteed acyclic and cycles are meaningful.

## Risks / Trade-offs

- More controls could clutter sidebar -> group controls into compact sections with clear labels and avoid nested cards.
- Client-side filtering could still slow down on very large graphs -> debounce text input and update class state without rebuilding simulation when possible.
- Keeping one HTML file can become hard to maintain -> split CSS/JS only if this change makes the template unwieldy.
- Context menus can obscure dense graph content -> keep the menu compact, clamp it inside the viewport, and close it on outside click, Escape, or action selection.
- Cycle focus may conflict with selected-stack focus -> make cycle selection an explicit mode that clears current stack selection and closes any node menu.
- API status can report global build state while multiple filters are requested -> show it as cache/build hint, not as precise per-request telemetry unless backend status becomes keyed.

## Migration Plan

1. Add UI structure and state helpers in `index.html`.
2. Add stack list, mode controls, and detail interactions using existing graph response.
3. Add status/error/empty rendering around existing `/api/status` and `/api/graph`.
4. Add performance guardrails: debounced inputs, simulation pause, no full reload for local search.
5. Add tests or fixtures for API metadata if backend changes are introduced.

Rollback: remove new UI blocks and restore previous template behavior. Backend contract remains compatible.

## Open Questions

- Should stack grouping remain `first-two-path-segments`, or should users choose grouping level?
- Should initial view default to full graph or grouped/collapsed graph when node count exceeds a threshold?
- Should cycle remediation include Terraform file paths, or only stack names in this iteration?
