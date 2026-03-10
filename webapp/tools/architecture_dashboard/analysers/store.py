"""Analyses a Vue component's lines of code to extract Vuex store interactions."""  # Add to line 1

import re

# Patterns to detect Vuex store interactions for analysis
READ_PATTERN = re.compile(r"\$store\.(?:state|getters)\.([a-zA-Z0-9_]+)")

# Pattern to detect Vuex store writes (commits and dispatches)
WRITE_PATTERN = re.compile(
    r'\$store\.(?:commit|dispatch)\s*\(\s*[\'"`]([^\'"`]+)[\'"`]'
)


def analyse(
    lines: list[str], comp_name: str, clean_path: str
) -> tuple[set[str], list[dict], dict[str, list[dict]]]:
    """Analyses a Vue component's lines of code to extract Vuex store interactions (reads and writes)."""
    store_items = set()
    reads, writes = [], []
    logs = []

    # Mini state-machine tracker for multiline defineEmits arrays
    for line_num, line in enumerate(lines, 1):
        # Parse read operations for state and getters
        for item in READ_PATTERN.findall(line):
            store_items.add(item)
            reads.append(item)
            logs.append(
                {
                    "comp": comp_name,
                    "item": item,
                    "action": "READ",
                    "file": clean_path,
                    "line": line_num,
                }
            )

        # Parse write operations for commits and dispatches
        for item in WRITE_PATTERN.findall(line):
            store_items.add(item)
            writes.append(item)
            logs.append(
                {
                    "comp": comp_name,
                    "item": item,
                    "action": "WRITE",
                    "file": clean_path,
                    "line": line_num,
                }
            )

    return store_items, reads, writes, logs
