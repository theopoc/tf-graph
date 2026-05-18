## ADDED Requirements

### Requirement: Detect dependency cycles using Tarjan SCC
The system SHALL run Tarjan's strongly-connected-components algorithm over the resolved edge set and return any SCCs with size > 1 as cycles in the `/api/graph` response.

#### Scenario: No cycles present
- **WHEN** the dependency graph is acyclic
- **THEN** the API response includes `"cycles": []`

#### Scenario: Single cycle detected
- **WHEN** stack A depends on stack B and stack B depends on stack A
- **THEN** the API response includes `"cycles": [["stack-a", "stack-b"]]` (order within cycle is implementation-defined)

#### Scenario: Multiple cycles detected
- **WHEN** the graph contains two independent cycles
- **THEN** both cycles are returned in the `cycles` array

### Requirement: Cycle edges rendered in red
The system SHALL render any link that participates in a cycle with red stroke in the D3 graph, distinct from normal link color.

#### Scenario: Cycle link highlighted
- **WHEN** the graph response contains a cycle involving stacks A and B
- **THEN** the SVG link element between A and B has CSS class `cycle` and renders with the `--red` CSS variable color

#### Scenario: Non-cycle links unaffected
- **WHEN** only some links are in cycles
- **THEN** non-cycle links retain their normal `--bg4` color

### Requirement: Cycle list in sidebar
The system SHALL display a "Cycles" section in the sidebar that lists each detected cycle as a comma-separated path of stack labels when cycles exist, and is hidden when `cycles` is empty.

#### Scenario: Cycles section visible with cycles
- **WHEN** the graph response contains at least one cycle
- **THEN** a "Cycles" section appears in the sidebar listing each cycle path with stack labels

#### Scenario: Cycles section hidden without cycles
- **WHEN** the graph response contains `"cycles": []`
- **THEN** no "Cycles" section is rendered in the sidebar

#### Scenario: Stats include cycle count
- **WHEN** cycles are detected
- **THEN** the stats display shows the number of cycles (e.g., `3 cycles`)
