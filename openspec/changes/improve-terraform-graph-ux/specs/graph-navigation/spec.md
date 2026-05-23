## ADDED Requirements

### Requirement: Searchable stack list
The system SHALL provide a searchable list of stacks that can select and focus graph nodes without requiring the user to locate the node visually first.

#### Scenario: Filter stack list by text
- **WHEN** the user enters text in the stack list search field
- **THEN** the list only shows stacks whose full path or label contains the entered text case-insensitively

#### Scenario: Select stack from list
- **WHEN** the user selects a stack from the list
- **THEN** the graph focuses that stack and the detail panel shows its dependency information

#### Scenario: Preserve selection across local search
- **WHEN** a stack is selected and the user changes local search text
- **THEN** the selected stack remains selected if it still exists in the current graph data

### Requirement: Node contextual dependency actions
The system SHALL open a compact contextual menu when the user clicks a graph node, with actions for outgoing dependencies, incoming dependents, and all direct neighbors.

#### Scenario: Open node action menu
- **WHEN** the user clicks a graph node
- **THEN** a contextual menu appears near the clicked node with "Depends on", "Used by", and "Neighbors" actions

#### Scenario: Show outgoing dependencies from menu
- **WHEN** the user selects "Depends on" from a node contextual menu
- **THEN** the selected stack and stacks it depends on remain emphasized while unrelated nodes and links are dimmed

#### Scenario: Show incoming dependents from menu
- **WHEN** the user selects "Used by" from a node contextual menu
- **THEN** the selected stack and stacks that depend on it remain emphasized while unrelated nodes and links are dimmed

#### Scenario: Show all direct neighbors from menu
- **WHEN** the user selects "Neighbors" from a node contextual menu
- **THEN** the selected stack, outgoing dependencies, and incoming dependents remain emphasized

#### Scenario: Close node action menu
- **WHEN** the user selects a menu action, clicks outside the menu, presses Escape, or starts another graph action
- **THEN** the contextual menu closes

### Requirement: Clickable node detail neighbors
The system SHALL render dependency and dependent rows in the node detail panel as selectable navigation targets.

#### Scenario: Select dependency from detail panel
- **WHEN** the user clicks a dependency row in the selected stack detail panel
- **THEN** that dependency becomes the selected stack

#### Scenario: Select dependent from detail panel
- **WHEN** the user clicks a dependent row in the selected stack detail panel
- **THEN** that dependent becomes the selected stack

### Requirement: Graph viewport controls
The system SHALL provide visible controls to fit the graph, reset filters, pause or resume layout simulation, and clear current selection.

#### Scenario: Pause layout simulation
- **WHEN** the user activates pause layout
- **THEN** node positions stop changing until the user resumes layout

#### Scenario: Reset exploration state
- **WHEN** the user activates reset
- **THEN** local search, selected stack, focus mode, and graph dimming return to default state without losing loaded graph data
