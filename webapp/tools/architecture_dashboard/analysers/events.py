"""Analyses a Vue component's lines of code to extract emitted and listened events."""

import re

# Patterns to detect programmatic event usage (emit, on, off) in both Options API and Composition API
PROG_PATTERN = re.compile(
    r'(?:eventBus\.|\$|\b)(emit|on|off)\s*\(\s*[\'"`]([^\'"`]+)[\'"`]'
)

# Template Listener Pattern
TEMPLATE_PATTERN = re.compile(r"(?:@|v-on:)([a-zA-Z0-9_-]+)\s*=")

# String Extractor for defineEmits Arrays
STRING_EXTRACTOR = re.compile(r'[\'"`]([a-zA-Z0-9_-]+)[\'"`]')

# Standard DOM events to ignore so they don't flood the graph
IGNORE_EVENTS = {
    "click",
    "input",
    "change",
    "submit",
    "keyup",
    "keydown",
    "keypress",
    "mouseover",
    "mouseout",
    "mouseenter",
    "mouseleave",
    "blur",
    "focus",
    "mousedown",
    "mouseup",
    "scroll",
    "resize",
    "drag",
    "drop",
}


# ruff: noqa: C901
def analyse(
    lines: list[str], comp_name: str, clean_path: str
) -> tuple[set[str], list[tuple[str, str, str]], dict[str, list[dict]]]:
    """Analyses a Vue component's lines of code to extract emitted and listened events."""
    events_found = set()
    edges = []
    logs = {"emit": [], "on": [], "off": []}

    # Mini state-machine tracker for multiline defineEmits arrays
    inside_define_emits = False

    for line_num, line in enumerate(lines, 1):
        # Programmatic & Composition API (emit('...'))
        for action, raw_evt in PROG_PATTERN.findall(line):
            evt_name = raw_evt.strip()
            events_found.add(evt_name)
            if action in ["emit", "on", "off"]:
                edges.append((comp_name, evt_name, action))
            logs[action].append(
                {
                    "comp": comp_name,
                    "event": evt_name,
                    "file": clean_path,
                    "line": line_num,
                }
            )

        # Template Listeners (@event="...")
        for raw_evt in TEMPLATE_PATTERN.findall(line):
            evt_name = raw_evt.strip()
            #if evt_name.lower() not in IGNORE_EVENTS:
            if evt_name.lower() not in {}:
                events_found.add(evt_name)
                edges.append((comp_name, evt_name, "on"))
                logs["on"].append(
                    {
                        "comp": comp_name,
                        "event": evt_name,
                        "file": clean_path,
                        "line": line_num,
                    }
                )

        # Vue 3 defineEmits Declarations
        if "defineEmits" in line or inside_define_emits:
            # Turn on capture mode
            if "defineEmits" in line:
                inside_define_emits = True

            # Extract any strings found on this current line
            for raw_evt in STRING_EXTRACTOR.findall(line):
                evt_name = raw_evt.strip()

                # Filter out accidental DOM strings
                if evt_name.lower() not in IGNORE_EVENTS:
                    events_found.add(evt_name)
                    # A declaration counts as an outgoing emit
                    edges.append((comp_name, evt_name, "emit"))
                    logs["emit"].append(
                        {
                            "comp": comp_name,
                            "event": evt_name,
                            "file": clean_path,
                            "line": line_num,
                        }
                    )

            # Turn off capture mode when the macro closes
            if ")" in line:
                inside_define_emits = False

    return events_found, edges, logs
