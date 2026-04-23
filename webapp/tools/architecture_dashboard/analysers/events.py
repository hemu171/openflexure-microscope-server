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


def _process_prog_events(
    line: str, line_num: int, comp: str, path: str, evts: set, edges: list, logs: dict
) -> None:
    """Process programmatic Composition API events."""
    for action, raw_evt in PROG_PATTERN.findall(line):
        evt_name = raw_evt.strip()
        evts.add(evt_name)
        if action in logs:
            edges.append((comp, evt_name, action))
            logs[action].append(
                {"comp": comp, "event": evt_name, "file": path, "line": line_num}
            )


def _process_template_events(
    line: str, line_num: int, comp: str, path: str, evts: set, edges: list, logs: dict
) -> None:
    """Process template listeners."""
    for raw_evt in TEMPLATE_PATTERN.findall(line):
        evt_name = raw_evt.strip()
        if evt_name.lower() not in IGNORE_EVENTS:
            evts.add(evt_name)
            edges.append((comp, evt_name, "on"))
            logs["on"].append(
                {"comp": comp, "event": evt_name, "file": path, "line": line_num}
            )


def analyse(
    lines: list[str], comp_name: str, clean_path: str
) -> tuple[set[str], list[tuple[str, str, str]], dict[str, list[dict]]]:
    """Analyses a Vue component's lines of code to extract emitted and listened events."""
    events_found = set()
    edges = []
    logs = {"emit": [], "on": [], "off": []}
    inside_define_emits = False

    for line_num, line in enumerate(lines, 1):
        # Hand off to our low-complexity external helpers
        _process_prog_events(
            line, line_num, comp_name, clean_path, events_found, edges, logs
        )
        _process_template_events(
            line, line_num, comp_name, clean_path, events_found, edges, logs
        )

        # Vue 3 defineEmits Declarations (Handled locally)
        if "defineEmits" in line:
            inside_define_emits = True

        if inside_define_emits:
            for raw_evt in STRING_EXTRACTOR.findall(line):
                evt_name = raw_evt.strip()
                if evt_name.lower() not in IGNORE_EVENTS:
                    events_found.add(evt_name)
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
