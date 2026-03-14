"""Build the data dashboard by analyzing the Vue.js codebase.

It walks through the source files, applies various analyzers to extract insights about:

1. events
2. store interactions
3. dependencies
4. complexity

Then compiles this information into a structured format for the dashboard.
Finally, it copies template files and injects the generated data for use in the frontend visualizations.

author: Antonio Anaya (kny5) antonio.anaya@kny5.work
project: The Open Flexure Microscope (https://openflexure.org/)
"""

import json
import logging
import os
import shutil
from collections import Counter, defaultdict

# Import modular analyzers
from analysers import complexity, dependencies, events, store

# Configuration, note: these may break on CI for artifact generation. Adjust as needed.
SEARCH_DIR = "./webapp/src"
TEMPLATE_DIR = "./webapp/tools/architecture_dashboard/template"
OUTPUT_DIR = "./apidocs/http/dist"

# These keywords are used to assign an initial category based on filename patterns.
# They were chosen based on the name conventions in the Open Flexure codebase,
# and can be adjusted if needed.
KEYWORDS = [
    "content",
    "control",
    "task",
    "setting",
    "settings",
    "step",
    "display",
    "viewer",
    "button",
    "buttons",
]

CATEGORY_SUFFIX_MAP = {
    ("content",): 0,
    ("control",): 1,
    ("task",): 2,
    ("setting", "settings"): 3,
    ("step",): 4,
    ("display",): 5,
    ("viewer",): 6,
    ("button", "buttons"): 7,
}

ALL_COMPONENTS = set()
COMPLEXITY_DATA = []
ALL_EVENTS = set()
EVENT_EDGES = []
EVENT_LOGS = defaultdict(list)
ALL_STORE_ITEMS = set()
STORE_EDGES = []
STORE_LOGS = []
DEPENDENCY_EDGES = []
SORTED_CATEGORIES = []

# logging configuration
logging.basicConfig(
    level=logging.INFO,  # Change to logging.DEBUG to see everything
    format="%(asctime)s | %(levelname)-8s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

logger = logging.getLogger("VueAnalyzer")


def get_events(lines: list[str], comp_name: str, clean_path: str) -> None:
    """Extract events emitted and listened to by the component, along with any relevant logs."""
    evt_found, evt_edges, evt_logs = events.analyse(lines, comp_name, clean_path)
    ALL_EVENTS.update(evt_found)
    EVENT_EDGES.extend(evt_edges)
    for k, value in evt_logs.items():
        EVENT_LOGS[k].extend(value)


def get_store(lines: list[str], comp_name: str, clean_path: str) -> None:
    """Extract store items read and written by the component, along with any relevant logs."""
    s_items, s_reads, s_writes, s_logs = store.analyse(lines, comp_name, clean_path)
    ALL_STORE_ITEMS.update(s_items)
    STORE_LOGS.extend(s_logs)
    for r in s_reads:
        STORE_EDGES.append(
            {
                "from": f"store_{r}",
                "to": f"comp_{comp_name}",
                "action": "read",
            }
        )
    for w in s_writes:
        STORE_EDGES.append(
            {
                "from": f"comp_{comp_name}",
                "to": f"store_{w}",
                "action": "write",
            }
        )


def get_dependencies(lines: list[str], comp_name: str) -> None:
    """Extract dependency edges for the component."""
    d_edges = dependencies.analyse(lines)
    for d in d_edges:
        DEPENDENCY_EDGES.append({"source": comp_name, "target": d})


def get_complexity(lines: list[str], content: str, clean_path: str, file: str) -> dict:
    """Extract complexity metrics for the component, such as lines of code and a computed complexity score."""
    loc = max(1, len(lines))
    stats = complexity.analyse(content, loc)

    c_data = {
        "name": clean_path,
        "short_name": file,
        "value": [loc, stats["score"], "tags"],
        "stats": stats,
    }

    if file.endswith(".vue"):
        COMPLEXITY_DATA.append(c_data)


def get_initial_category(comp_name: str) -> tuple[int, bool]:
    """Assign an initial category based on filename patterns."""
    name_lower = comp_name.lower()
    name_no_ext, ext = os.path.splitext(name_lower)

    # Ambiguity Check
    found_keywords = [kw for kw in KEYWORDS if kw in name_no_ext]
    normalized_kws = {kw.replace("settings", "setting") for kw in found_keywords}

    # Use any() to collapse the for-loop into a single boolean evaluation
    is_ambiguous = len(normalized_kws) > 1 or any(
        name_no_ext.startswith(kw) and name_no_ext != kw for kw in found_keywords
    )

    # Category Assignment
    if ext == ".js":
        return 8, is_ambiguous

    # Loop through our map. .endswith() accepts tuples natively!
    for suffixes, cat_idx in CATEGORY_SUFFIX_MAP.items():
        if name_no_ext.endswith(suffixes):
            return cat_idx, is_ambiguous

    # Default fallback for 'Other'
    return 9, is_ambiguous


def sort_and_cluster_dependencies(dependency_edges: list) -> dict:
    """Process dependency edges to assign categories, reintegrate 'Other' components, and compute inter-group weights."""
    neighbors = defaultdict(set)
    connection_counts = defaultdict(int)
    comp_info = {}

    # Build initial graph mappings
    for edge in dependency_edges:
        source, target = edge["source"], edge["target"]
        neighbors[source].add(target)
        neighbors[target].add(source)
        connection_counts[source] += 1
        connection_counts[target] += 1

    # Initial Category Assignment
    for comp in neighbors:
        cat_idx, is_ambig = get_initial_category(comp)
        comp_info[comp] = {
            "cat": cat_idx,
            "ambig": is_ambig,
            "reintegrated": False,
        }

    other_cat_index = 9
    grouped_by_category = defaultdict(list)

    # Reintegrate 'Other' components & Group by category (Merged into one loop!)
    for comp, info in comp_info.items():
        if info["cat"] == other_cat_index:
            # List comprehension to quickly grab valid neighbor categories
            valid_n_cats = [
                comp_info[n]["cat"]
                for n in neighbors[comp]
                if comp_info[n]["cat"] != other_cat_index
            ]

            # Use Counter to instantly find the most common category without manual loops
            if valid_n_cats:
                info["cat"] = Counter(valid_n_cats).most_common(1)[0][0]
                info["reintegrated"] = True

        # Immediately place the component into its final category group
        grouped_by_category[info["cat"]].append(comp)

    inter_group_weights = defaultdict(lambda: defaultdict(int))
    group_total_weights = defaultdict(int)

    # Calculate Weights using the finalized categories
    for edge in dependency_edges:
        s_cat = comp_info[edge["source"]]["cat"]
        t_cat = comp_info[edge["target"]]["cat"]

        if s_cat != t_cat:
            inter_group_weights[s_cat][t_cat] += 1
            inter_group_weights[t_cat][s_cat] += 1

        group_total_weights[s_cat] += 1
        group_total_weights[t_cat] += 1

    return {
        "edges": dependency_edges,
        "neighbors": neighbors,
        "connection_counts": connection_counts,
        "comp_info": comp_info,
        "grouped_by_category": grouped_by_category,
        "group_total_weights": group_total_weights,
        "inter_group_weights": inter_group_weights,
    }


def _sort_categories(all_active_cats: list[int], graph_data: dict) -> list[int]:
    """Sort categories using a greedy daisy-chaining approach based on weights."""
    if not all_active_cats:
        return []

    start_cat = max(
        all_active_cats, key=lambda c: graph_data["group_total_weights"][c]
    )
    sorted_cats = [start_cat]
    unplaced = set(all_active_cats)
    unplaced.remove(start_cat)

    while unplaced:
        current_cat = sorted_cats[-1]
        best_next = max(
            unplaced,
            key=lambda c: (
                graph_data["inter_group_weights"][current_cat][c],
                graph_data["group_total_weights"][c],
            ),
        )
        sorted_cats.append(best_next)
        unplaced.remove(best_next)

    return sorted_cats


def _sort_components_in_category(unclustered: list[str], graph_data: dict) -> list[str]:
    """Sort components within a specific category based on shared connections."""
    if not unclustered:
        return []

    unclustered.sort(
        key=lambda x: graph_data["connection_counts"][x], reverse=True
    )
    clustered = [unclustered.pop(0)]

    while unclustered:
        current_node = clustered[-1]
        current_neighbors = graph_data["neighbors"][current_node]

        best_match_idx = 0
        max_shared_connections = -1

        for i, candidate in enumerate(unclustered):
            shared = len(
                current_neighbors.intersection(graph_data["neighbors"][candidate])
            )
            if shared > max_shared_connections or (
                shared == max_shared_connections
                and graph_data["connection_counts"][candidate]
                > graph_data["connection_counts"][unclustered[best_match_idx]]
            ):
                max_shared_connections = shared
                best_match_idx = i

        clustered.append(unclustered.pop(best_match_idx))

    return clustered


def data_greedy_sorting(all_active_cats: list[int], circular_graph_data: dict) -> list:
    """Apply a greedy daisy-chaining approach to sort categories and components."""
    # Sort the categories
    sorted_categories = _sort_categories(all_active_cats, circular_graph_data)

    # Update global tracking if you still rely on SORTED_CATEGORIES globally
    SORTED_CATEGORIES.clear()
    SORTED_CATEGORIES.extend(sorted_categories)

    sorted_dep_components = []

    # Sort the components inside each category
    for cat_idx in sorted_categories:
        # Pass a copy of the list [:] so we don't accidentally mutate the original graph data
        unclustered = circular_graph_data["grouped_by_category"][cat_idx][:]
        clustered = _sort_components_in_category(unclustered, circular_graph_data)
        sorted_dep_components.extend(clustered)

    return sorted_dep_components


def format_circular_graph(
    circular_graph_data: dict, sorted_dep_components: list
) -> None:
    """Format the node data for the circular graph, applying flags for ambiguous and reintegrated components."""
    dep_nodes = []
    for c in sorted_dep_components:
        info = circular_graph_data["comp_info"][c]
        size = min(10 + (circular_graph_data["connection_counts"][c] * 1.5), 40)

        node_data = {
            "name": c,
            "symbolSize": size,
            "category": info["cat"],
            "value": circular_graph_data["connection_counts"][c],
            "ambiguous": info["ambig"],
            "reintegrated": info["reintegrated"],
        }

        flags = []
        if info["ambig"]:
            flags.append("⚠️")
        if info["reintegrated"]:
            flags.append("🔄")

        if flags:
            node_data["label"] = {"formatter": "{b} " + "".join(flags)}

        dep_nodes.append(node_data)
    return dep_nodes


def inject_output(dashboard_data: dict) -> None:
    """Process output: copy template files and inject the generated data for use in the frontend visualizations."""
    # Output
    logger.info("Generating Dashboard files...")
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    shutil.copy(
        os.path.join(TEMPLATE_DIR, "index.html"), os.path.join(OUTPUT_DIR, "index.html")
    )
    shutil.copy(
        os.path.join(TEMPLATE_DIR, "styles.css"), os.path.join(OUTPUT_DIR, "styles.css")
    )
    shutil.copy(
        os.path.join(TEMPLATE_DIR, "app.js"), os.path.join(OUTPUT_DIR, "app.js")
    )

    # Inject data as a global JS object
    with open(os.path.join(OUTPUT_DIR, "data.js"), "w", encoding="utf-8") as f:
        f.write(f"window.DashboardData = {json.dumps(dashboard_data)};")

    logger.info(f"Success, artifacts generated at '{OUTPUT_DIR}/index.html' .")


def add_markdown_docs() -> str:
    """Read the markdown documentation file and return its contents as a string."""
    docs_path = "webapp/tools/architecture_dashboard/vue_architecture_dashboard.md"

    try:
        with open(docs_path, "r", encoding="utf-8") as f:
            documentation_md = f.read()
        logger.info(f"Successfully loaded documentation markdown from '{docs_path}'.")
    except Exception as e:
        documentation_md = f"# Error Loading Docs\nCould not find `{docs_path}`.\n\nError: {e}"
        logger.error(f"Error loading documentation markdown: {e}")

    return documentation_md


def build() -> None:
    """Build the dashboard data and generate output files."""
    logger.info("Running Analyzers...")

    for root, _, files in os.walk(SEARCH_DIR):
        for file in files:
            if file.endswith((".vue", ".js")):
                filepath = os.path.join(root, file)
                clean_path = os.path.relpath(filepath, SEARCH_DIR).replace("\\", "/")
                comp_name = os.path.basename(filepath).strip()
                ALL_COMPONENTS.add(comp_name)

                try:
                    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                        content = f.read()
                        lines = content.split("\n")
                except Exception:
                    continue

                # Analyse Events
                get_events(lines, comp_name, clean_path)

                # Analyze Store
                get_store(lines, comp_name, clean_path)

                # Analyze Dependencies (Circular Graph)
                get_dependencies(lines, comp_name)

                # Analyze Complexity (Vue only)
                get_complexity(lines, content, clean_path, file)

    COMPLEXITY_DATA.sort(key=lambda x: x["value"][1], reverse=True)

    formatted_edges_evt = []
    for c, e, a in EVENT_EDGES:
        formatted_edges_evt.append({"from": c, "to": e, "action": a})

    # Sort, Categorize, & Cluster Dependencies for the Circular Graph
    circular_graph_data = sort_and_cluster_dependencies(DEPENDENCY_EDGES)
    all_active_cats = list(circular_graph_data["grouped_by_category"].keys())

    # Apply Greedy Daisy-Chaining to Categories
    sorted_dep_components = data_greedy_sorting(all_active_cats, circular_graph_data)

    # Format the Node Data with Flags
    # These flags represent, if a component name is ambiguous (matches multiple categories),
    # or was reintegrated from 'Other' based on its connections.
    # This helps highlight potentially miscategorized files in the graph, and identify fixing on naming conventions.

    dep_nodes = format_circular_graph(circular_graph_data, sorted_dep_components)

    docs_text = add_markdown_docs()

    # Compile all data into a single structure for the dashboard
    dashboard_data = {
        "documentation": docs_text,
        "events": {
            "nodes": {
                "comp": [
                    {"id": c, "label": c, "group": "comp"} for c in ALL_COMPONENTS
                ],
                "evt": [{"id": e, "label": e, "group": "event"} for e in ALL_EVENTS],
            },
            "edges": formatted_edges_evt,
        },
        "eventLogs": EVENT_LOGS,
        "store": {
            "nodes": {
                "store": [
                    {"id": f"store_{i}", "label": i, "group": "store"}
                    for i in ALL_STORE_ITEMS
                ],
                "comp": [
                    {"id": f"comp_{c}", "label": c, "group": "comp"}
                    for c in ALL_COMPONENTS
                ],
            },
            "edges": STORE_EDGES,
        },
        "storeLogs": STORE_LOGS,
        "dependencies": {"nodes": dep_nodes, "links": DEPENDENCY_EDGES},
        "complexity": COMPLEXITY_DATA,
    }

    # Process output
    inject_output(dashboard_data)


if __name__ == "__main__":
    build()
