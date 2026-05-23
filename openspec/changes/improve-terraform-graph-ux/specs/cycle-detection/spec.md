## MODIFIED Requirements

### Requirement: Cycle list in sidebar
The system SHALL display a "Cycles" section in the sidebar that lists each detected cycle as a navigable path of stack labels when cycles exist, and is hidden when `cycles` is empty.

#### Scenario: Cycles section visible with cycles
- **WHEN** the graph response contains at least one cycle
- **THEN** a "Cycles" section appears in the sidebar listing each cycle path with stack labels

#### Scenario: Cycles section hidden without cycles
- **WHEN** the graph response contains `"cycles": []`
- **THEN** no "Cycles" section is rendered in the sidebar

#### Scenario: Stats include cycle count
- **WHEN** cycles are detected
- **THEN** the stats display shows the number of cycles (e.g., `3 cycles`)

#### Scenario: Select cycle from sidebar
- **WHEN** the user selects a cycle from the cycles section
- **THEN** the graph emphasizes all stacks and links participating in that cycle

#### Scenario: Select stack from cycle
- **WHEN** the user selects a stack label within a listed cycle
- **THEN** that stack becomes the selected stack and its detail panel is shown
