## ADDED Requirements

### Requirement: Responsive interaction on dense graphs
The system SHALL keep local graph interactions responsive for graphs with at least 200 nodes and 500 links on a typical developer laptop.

#### Scenario: Local search avoids API reload
- **WHEN** the user changes local search text
- **THEN** the interface updates node and link emphasis without calling `/api/graph`

#### Scenario: Group toggles avoid API reload
- **WHEN** the user toggles graph groups
- **THEN** the interface updates node and link emphasis without calling `/api/graph`

#### Scenario: Selection avoids graph rebuild
- **WHEN** the user selects a stack from the graph or stack list
- **THEN** the interface updates focus classes and detail content without rebuilding the D3 simulation

### Requirement: Debounced server-side filtering
The system SHALL debounce server-side graph filter requests to avoid excessive rebuilds while users type.

#### Scenario: Rapid filter typing
- **WHEN** the user types multiple characters into the server-side stack filter within the debounce interval
- **THEN** the interface sends only the final filter value to `/api/graph`

### Requirement: Stable dense-graph controls
The system SHALL provide controls that reduce motion and visual clutter on dense graphs.

#### Scenario: Pause simulation after graph settles
- **WHEN** the graph has rendered and the user pauses the simulation
- **THEN** labels, nodes, and links remain in stable positions for inspection

#### Scenario: Hide labels option
- **WHEN** the user disables labels
- **THEN** node labels are hidden while nodes and links remain interactive
