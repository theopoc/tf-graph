## 1. UI State And Layout

- [x] 1.1 Add structured state for selected stack, focus mode, active cycle, label visibility, layout paused state, and active server-side filter.
- [x] 1.2 Rework the sidebar into compact sections for overview metrics, graph controls, filters, stack list, selected stack detail, groups, and cycles.
- [x] 1.3 Add controls for fit graph, clear selection, reset filters, pause/resume layout, and show/hide labels.
- [x] 1.4 Remove global dependency focus buttons from Graph Controls.
- [x] 1.5 Add compact node contextual menu markup and styling.

## 2. Stack Navigation

- [x] 2.1 Build a searchable stack list from loaded graph data using full path, label, group, degree, inbound count, and outbound count.
- [x] 2.2 Wire stack list selection to the same focus path as graph node selection.
- [x] 2.3 Add explicit focus modes for outgoing dependencies, incoming dependents, and all direct neighbors.
- [x] 2.4 Make dependency and dependent rows in the detail panel clickable navigation targets.
- [x] 2.5 Open the contextual menu when a graph node is clicked.
- [x] 2.6 Wire contextual menu actions to Depends on, Used by, and Neighbors focus modes.
- [x] 2.7 Close contextual menu on outside click, action selection, Escape, and graph/cycle state changes.

## 3. Cycle Navigation

- [x] 3.1 Render cycle rows as selectable items that focus only stacks and links participating in the selected cycle.
- [x] 3.2 Make stack labels inside cycle rows selectable so users can jump from a cycle to a stack detail view.
- [x] 3.3 Preserve existing red cycle edge styling while adding selected-cycle emphasis.

## 4. Status, Empty, And Error States

- [x] 4.1 Show cache/build/ready/error status with elapsed time while graph data loads.
- [x] 4.2 Add retry behavior when `/api/graph` fails.
- [x] 4.3 Add empty state for zero-node results and filtered zero-match results.
- [x] 4.4 Show node, edge, group, cycle, and active-filter metrics for the current graph scope.

## 5. Large Graph Performance

- [x] 5.1 Ensure local search, group toggles, focus modes, and stack selection update DOM classes without calling `/api/graph`.
- [x] 5.2 Keep server-side stack filter debounced and ensure rapid typing sends only the final request.
- [x] 5.3 Avoid rebuilding the D3 simulation for local focus changes.
- [ ] 5.4 Validate interaction responsiveness with a graph of at least 200 nodes and 500 links, using a generated fixture if needed.

## 6. Verification

- [x] 6.1 Add or update tests for any backend graph metadata added for the UI.
- [ ] 6.2 Manually verify graph load, search, stack list selection, focus modes, cycle navigation, error/empty states, and layout pause/resume in the browser.
- [x] 6.3 Run project validation commands and record any limits that remain out of scope.

## Verification Notes

- `python3 -m compileall src` passed.
- Inline JavaScript syntax check with Node passed.
- Local Flask app served `/` and `/api/status`.
- Empty filtered graph API returned zero-node graph for `filter=no-such-stack`.
- Browser automation limit: bundled Playwright has no browser binary installed, and local Google Chrome headless aborted before page load. Manual browser interaction remains open.
- Large fixture limit: no 200-node/500-link fixture was added in this pass. Existing cached graph used for API review has 152 nodes and 322 links.
- Context menu follow-up: inline JavaScript syntax check passed after removing global focus buttons and adding node menu actions.
