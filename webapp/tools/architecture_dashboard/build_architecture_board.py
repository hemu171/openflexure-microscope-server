"""
This script serves as the main builder for analyzing the Vue.js codebase and generating a data dashboard.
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

import os
import json
import shutil
from collections import defaultdict

# Import modular analyzers
from analysers import events, store, complexity, dependencies

# Configuration, note: these may break on CI for artifact generation. Adjust as needed.
SEARCH_DIR = "./webapp/src"
TEMPLATE_DIR = "./webapp/tool/architecture_dashboard/template"
OUTPUT_DIR = "./webapp/tool/architecture_dashboard/dist"


def build():
    """Main function to build the dashboard data and generate output files."""
    print("Running Analyzers...")

    # Track Component Data
    all_components = set()

    # Track Event Data
    all_events = set()
    event_edges = []
    event_logs = {"emit": [], "on": [], "off": []}

    # Track Store Data
    all_store_items = set()
    store_edges = []
    store_logs = []

    # Track Dependency Data
    dependency_edges = []

    # Track Complexity Data
    complexity_data = []

    for root, _, files in os.walk(SEARCH_DIR):
        for file in files:
            if file.endswith((".vue", ".js")):
                filepath = os.path.join(root, file)
                clean_path = os.path.relpath(filepath, SEARCH_DIR).replace("\\", "/")
                comp_name = os.path.basename(filepath).strip()
                all_components.add(comp_name)

                try:
                    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                        content = f.read()
                        lines = content.split("\n")
                except Exception:
                    continue

                # 1. Analyze Events
                evt_found, evt_edges, evt_logs = events.analyze(
                    lines, comp_name, clean_path
                )
                all_events.update(evt_found)
                event_edges.extend(evt_edges)
                for k in event_logs:
                    event_logs[k].extend(evt_logs[k])

                # Analyze Store (State Map)
                s_items, s_reads, s_writes, s_logs = store.analyze(
                    lines, comp_name, clean_path
                )
                all_store_items.update(s_items)
                store_logs.extend(s_logs)
                for r in s_reads:
                    store_edges.append(
                        {
                            "from": f"store_{r}",
                            "to": f"comp_{comp_name}",
                            "action": "read",
                        }
                    )
                for w in s_writes:
                    store_edges.append(
                        {
                            "from": f"comp_{comp_name}",
                            "to": f"store_{w}",
                            "action": "write",
                        }
                    )

                # Analyze Dependencies (Circular Graph)
                deps = dependencies.analyze(lines)
                for d in deps:
                    dependency_edges.append({"source": comp_name, "target": d})

                # 4. Analyze Complexity (Vue only)
                if file.endswith(".vue"):
                    loc = max(1, len(lines))
                    stats = complexity.analyze(content, loc)
                    complexity_data.append(
                        {
                            "name": clean_path,
                            "short_name": file,
                            "value": [loc, stats["score"], "tags"],
                            "stats": stats,
                        }
                    )

    # Prepare JS Data Payload
    complexity_data.sort(key=lambda x: x["value"][1], reverse=True)

    formatted_edges_evt = []
    for c, e, a in event_edges:
        formatted_edges_evt.append({"from": c, "to": e, "action": a})

    # Sort, Categorize, & Cluster Dependencies for the Circular Graph

    # Map all relationships for each component
    neighbors = defaultdict(set)
    for edge in dependency_edges:
        neighbors[edge["source"]].add(edge["target"])
        neighbors[edge["target"]].add(edge["source"])

    connection_counts = {c: len(neighbors[c]) for c in all_components}

    # These keywords are used to assign an initial category based on filename patterns.
    # They were chosen based on the name conventions in the Open Flexure codebase,
    # and can be adjusted if needed.
    keywords = [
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

    def get_initial_category(comp_name):
        """Assign an initial category based on filename patterns."""
        name_lower = comp_name.lower()
        name_no_ext, ext = os.path.splitext(name_lower)

        found_keywords = [kw for kw in keywords if kw in name_no_ext]

        normalized_kws = set(
            [
                kw.replace("settings", "setting").replace("buttons", "button")
                for kw in found_keywords
            ]
        )
        is_ambiguous = len(normalized_kws) > 1

        for kw in found_keywords:
            if name_no_ext.startswith(kw) and name_no_ext != kw:
                is_ambiguous = True

        # categorize based on keywords, with a default of 'Other' (9).
        # JS files get their own category (8) since they often contain mixed logic and are harder to categorize by name patterns.
        # Adjust categories and keywords as needed for specific codebase and naming conventions.
        cat_idx = 9  # Other
        if ext == ".js":
            cat_idx = 8
        elif name_no_ext.endswith("content"):
            cat_idx = 0
        elif name_no_ext.endswith("control"):
            cat_idx = 1
        elif name_no_ext.endswith("task"):
            cat_idx = 2
        elif name_no_ext.endswith("setting") or name_no_ext.endswith("settings"):
            cat_idx = 3
        elif name_no_ext.endswith("step"):
            cat_idx = 4
        elif name_no_ext.endswith("display"):
            cat_idx = 5
        elif name_no_ext.endswith("viewer"):
            cat_idx = 6
        elif name_no_ext.endswith("button") or name_no_ext.endswith("buttons"):
            cat_idx = 7

        return cat_idx, is_ambiguous

    # Pass 1: Assign initial categories based strictly on names
    comp_info = {}
    for c in all_components:
        cat_idx, is_ambig = get_initial_category(c)
        comp_info[c] = {"cat": cat_idx, "ambig": is_ambig, "reintegrated": False}

    # Pass 2: Re-integrate highly connected "Other" components
    for c in all_components:
        # If it is in 'Other' and has MORE than 3 connections
        # This moves all components with more than 3 connections out of 'Other',
        #  which is a bit aggressive but helps clean up the graph. Adjust threshold as needed.
        if comp_info[c]["cat"] == 9 and connection_counts[c] > 0:
            neighbor_tallies = defaultdict(int)

            # Tally up the categories of all the files it talks to
            for n in neighbors[c]:
                n_cat = comp_info[n]["cat"]
                # Try to pull it into a named group, skip 'Other' and 'JS'
                if n_cat != 9 and n_cat != 8:
                    neighbor_tallies[n_cat] += 1

            if neighbor_tallies:
                # Find the category it interacts with the most and re-assign it
                best_cat = max(neighbor_tallies, key=neighbor_tallies.get)
                comp_info[c]["cat"] = best_cat
                comp_info[c]["reintegrated"] = True

    # Build the Group Matrix based on the finalized categories
    grouped_by_category = defaultdict(list)
    for c in all_components:
        grouped_by_category[comp_info[c]["cat"]].append(c)

    inter_group_weights = defaultdict(lambda: defaultdict(int))
    group_total_weights = defaultdict(int)

    for edge in dependency_edges:
        src_cat = comp_info[edge["source"]]["cat"]
        tgt_cat = comp_info[edge["target"]]["cat"]

        group_total_weights[src_cat] += 1
        group_total_weights[tgt_cat] += 1

        if src_cat != tgt_cat:
            inter_group_weights[src_cat][tgt_cat] += 1
            inter_group_weights[tgt_cat][src_cat] += 1

    # Apply Greedy Daisy-Chaining to Categories
    all_active_cats = list(grouped_by_category.keys())
    sorted_categories = []

    if all_active_cats:
        start_cat = max(all_active_cats, key=lambda c: group_total_weights[c])
        sorted_categories.append(start_cat)
        unplaced = set(all_active_cats)
        unplaced.remove(start_cat)

        while unplaced:
            current_cat = sorted_categories[-1]
            best_next = max(
                unplaced,
                key=lambda c: (
                    inter_group_weights[current_cat][c],
                    group_total_weights[c],
                ),
            )
            sorted_categories.append(best_next)
            unplaced.remove(best_next)

    # Apply Greedy Clustering within each category
    sorted_dep_components = []
    for cat_idx in sorted_categories:
        unclustered = grouped_by_category[cat_idx]
        if not unclustered:
            continue

        unclustered.sort(key=lambda x: connection_counts[x], reverse=True)
        clustered = [unclustered.pop(0)]

        while unclustered:
            current_node = clustered[-1]
            current_neighbors = neighbors[current_node]

            best_match_idx = 0
            max_shared_connections = -1

            for i, candidate in enumerate(unclustered):
                shared = len(current_neighbors.intersection(neighbors[candidate]))
                if shared > max_shared_connections or (
                    shared == max_shared_connections
                    and connection_counts[candidate]
                    > connection_counts[unclustered[best_match_idx]]
                ):
                    max_shared_connections = shared
                    best_match_idx = i

            clustered.append(unclustered.pop(best_match_idx))

        sorted_dep_components.extend(clustered)

    # Format the Node Data with Flags
    # These flags represent, if a component name is ambiguous (matches multiple categories),
    # or was reintegrated from 'Other' based on its connections.
    # This helps highlight potentially miscategorized files in the graph, and identify fixing on naming conventions.

    dep_nodes = []
    for c in sorted_dep_components:
        info = comp_info[c]
        size = min(10 + (connection_counts[c] * 1.5), 40)

        node_data = {
            "name": c,
            "symbolSize": size,
            "category": info["cat"],
            "value": connection_counts[c],
            "ambiguous": info["ambig"],
            "reintegrated": info["reintegrated"],
        }

        flags = []
        if info["ambig"]:
            flags.append("⚠️")
        if info["reintegrated"]:
            flags.append("🔄")

        if flags:
            node_data["label"] = {
                "formatter": "{b} " + "".join(flags),
                # 'fontWeight': 'bold'
            }

            # Commented code for potential styling based on flags, can be re-enabled if desired
            # if info['ambig']:
            # node_data['label']['color'] = '#ef4444'
            # node_data['itemStyle'] = {'borderColor': '#ef4444', 'borderWidth': 2}
            # elif info['reintegrated']:
            # node_data['label']['color'] = '#0ea5e9' # Cyan
            # node_data['itemStyle'] = {'borderType': 'dashed', 'borderColor': '#0ea5e9', 'borderWidth': 2}

        dep_nodes.append(node_data)

    dashboard_data = {
        "events": {
            "nodes": {
                "comp": [
                    {"id": c, "label": c, "group": "comp"} for c in all_components
                ],
                "evt": [{"id": e, "label": e, "group": "event"} for e in all_events],
            },
            "edges": formatted_edges_evt,
        },
        "eventLogs": event_logs,
        "store": {
            "nodes": {
                "store": [
                    {"id": f"store_{i}", "label": i, "group": "store"}
                    for i in all_store_items
                ],
                "comp": [
                    {"id": f"comp_{c}", "label": c, "group": "comp"}
                    for c in all_components
                ],
            },
            "edges": store_edges,
        },
        "storeLogs": store_logs,
        "dependencies": {"nodes": dep_nodes, "links": dependency_edges},
        "complexity": complexity_data,
    }

    # Output
    print("Generating Dashboard files...")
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

    print(f"Success, artifacts generated at '{OUTPUT_DIR}/index.html' .")


if __name__ == "__main__":
    build()
