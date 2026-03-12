# Vue Architecture Dashboard

## Usage

### GITLAB Continuous Integration

This Python script runs at Continuous Integration level automatically.
The pipeline is specified at .gitlab-ci.yml as "vue-architecture-audit".

This means pipeline script executes at project root, 
and artifact (outputs) will have a life of 1 week in GitLab storage.

```
vue-architecture-audit: <- pipeline section name
  stage: analysis
  extends: 
    - .python
    - .rules_common
  script:
    # Execute the python script from the root
    - python webapp/tools/architecture_dashboard/build_architecture_board.py <- this is the command.
  artifacts:
    name: "vue-architecture-${CI_COMMIT_REF_NAME}-${CI_COMMIT_SHORT_SHA}"
    paths:
      # Expose the generated directory
      - webapp/tools/architecture_dashboard/dist_dashboard/
    expire_in: 1 week
    expose_as: "Architecture Dashboard"
```


### Run locally

This is useful when writing code and debugging, during migration and Long-Term maintenance.

From the RPi SSH or a local install setup for development run from the project root:

```
python webapp/tools/architecture_dashboard/build_architecture_board.py
```

#### Output:

```
2026-03-10 19:16:57 | INFO     | Running Analyzers...
2026-03-10 19:16:57 | INFO     | Generating Dashboard files...
2026-03-10 19:16:57 | INFO     | Success, artifacts generated at './webapp/tools/architecture_dashboard/dist/index.html' .
```

## Purpose

This dashboard is a tool for visualising the UI components, hierarchy, interaction, flow, and relationship. 
The idea is to understand and find insights that would be complicated to understand as code, by reading the
source code, and identifying patterns using REGEX parsers, getting data from this parsing process, then
plotting into a suitable graph for visualisation.

## Code

The code is divided into:

1. Analysers
2. Template
3. Main Script

## Analysers

This analysers are responsible for setting up the REGEX parsing code for pattern matching.
Crawls and reads the files matching the given pattern, stores every occurrence, outputs a formatted dictionary.
Each analyser is imported into the main script.

### Component Dependencies

This is a visualisation for the imports relationship between all components.

#### Groups

Groups are designated manually based on observed name convention, usually keyword names in vue files. 
A sorting, pools components without a clear name convention to the 'other' group.
Finally, from the 'other' group we pull out to a nearest group based on connections.

1. Content
2. Control
3. Task
4. Setting
5. Step
6. Display
7. Viewer
8. Button
9. Javascript
10. Other

#### Sorting

The groups are sorted by group, then the components based on the nearest connection to neighbouring groups.
Previously the components were sorted from more to less connections clock-wise but this produced a "fur-ball" effect.

#### Labels

These labels are meant to indicate a found insight to be used to change the name of the vue componeny following the identified naming convention.

1. Ambiguous name: ⚠️
2. Relocated from 'other': 🔄

#### Interactive graph

1. Hide and show groups by clicking on their labels below the graph on the labels tab.
2. Click components and highlight their connections.
3. Highlight components by clicking their connecting lines.
4. Zoom in and out.

### Code Complexity

This visualization provides a high-level overview of the maintainability and size of the Vue components using a Treemap chart. 

#### Metrics
1. **Size (Lines of Code):** The physical area/size of each block in the treemap represents the total Lines of Code (LOC) for that specific component. Larger blocks indicate larger files.
2. **Color (Complexity Score):** The color gradient indicates the computed complexity score of the component. It scales from Green (low complexity/healthy) to Blue (moderate) to Red (high complexity/needs refactoring).

#### Interactive graph
1. Hover over any block to view a tooltip detailing the exact component name, LOC, and numeric complexity score.
2. Use the sidebar to view a descending list of the most complex components.
3. Clicking an item in the sidebar will automatically highlight the corresponding block in the Treemap.

### Events

This is a force-directed network graph that visualizes the communication flow between components via custom events (the Event Bus or `$emit` / `$on` patterns).

#### Nodes and Edges
* **Component Nodes:** Represented as white rectangular boxes.
* **Event Nodes:** Represented as purple elliptical nodes.
* **Emit (Fire):** Solid indigo lines pointing from a component to an event, indicating the component triggers the event.
* **On (Listen):** Solid lines pointing from an event to a component, indicating the component is listening for it.
* **Off (Remove):** Dashed red lines indicating a component is actively destroying an event listener.

#### Interactive graph
1. **Sidebar Navigation:** Events are grouped by action (`EMIT`, `ON`, `OFF`). Clicking a specific log in the sidebar will smoothly pan and zoom the camera directly to those connected nodes.
2. **Physics Engine:** Nodes can be dragged and rearranged organically.
3. **Toggle Minor Events:** A checkbox above the graph allows you to show or hide "noisy" native events (like `click` or `input`), which are rendered as faint, transparent gray dashed lines to prevent graph clutter.

### Store

This is a hub-and-spoke force-directed graph that maps how components interact with the centralized state management (Vuex / Pinia). Because store properties often act as massive hubs with dozens of components orbiting them, this graph utilizes a Barnes-Hut physics simulation to organically fan out the nodes and prevent overlapping.

#### Nodes and Edges
* **Component Nodes:** Represented as white rectangular boxes.
* **Store Nodes:** Represented as large, green, pill-shaped hubs indicating a specific state property or getter.
* **Write / Commit:** Solid indigo lines indicating a component mutates or writes to that state.
* **Read State:** Dashed lines indicating a component consumes or watches that state.

#### Interactive graph
1. **Sidebar Navigation:** Operations are cleanly separated into `WRITE OPERATIONS` and `READ OPERATIONS`. Clicking an item will instantly target and zoom the graph to the specific component and store hub.
2. **Physics Engine:** The Barnes-Hut solver automatically stabilizes the graph, but nodes can be dragged to manipulate the layout.

### Network API Map

WIP