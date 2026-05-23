## ADDED Requirements

### Requirement: Graph load status
The system SHALL show graph loading progress that distinguishes cache hits, graph builds, ready state, and failed loads.

#### Scenario: Cache hit shown during load
- **WHEN** `/api/status` reports `cached: true` while a graph request is loading
- **THEN** the loading state indicates that cached graph data is being loaded

#### Scenario: Build shown during load
- **WHEN** `/api/status` reports `state: "building"` while a graph request is loading
- **THEN** the loading state indicates that the graph is being built and shows elapsed time

#### Scenario: Failed load shown with recovery action
- **WHEN** `/api/graph` fails
- **THEN** the interface shows the error and offers a retry action

### Requirement: Empty graph state
The system SHALL explain empty graph results instead of rendering only blank graph space.

#### Scenario: No stacks found
- **WHEN** `/api/graph` returns zero nodes
- **THEN** the interface shows an empty state explaining that no Terraform remote-state dependencies were found

#### Scenario: Filter has no matches
- **WHEN** a server-side stack filter returns zero nodes
- **THEN** the interface shows that the active filter has no matching stacks and provides a way to clear the filter

### Requirement: Summary metrics
The system SHALL show summary metrics for current graph scope.

#### Scenario: Metrics displayed for loaded graph
- **WHEN** graph data is loaded
- **THEN** the interface displays node count, edge count, group count, cycle count, and active server-side filter

#### Scenario: Metrics update after filter
- **WHEN** the user changes the server-side stack filter and new graph data is loaded
- **THEN** the summary metrics reflect the filtered graph data
