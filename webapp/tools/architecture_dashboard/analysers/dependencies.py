"""Extracts component dependencies from Vue files."""

import re
import os

# Pattern to detect Vue component imports for dependency analysis
IMPORT_PATTERN = re.compile(r'import\s+.*?from\s+[\'"]([^\'"]+\.vue)[\'"]')


def analyse(lines: list[str]) -> set[str]:
    """Analyzes a Vue component's lines of code to extract its dependencies on other components."""
    deps = set()
    for line in lines:
        for child_path in IMPORT_PATTERN.findall(line):
            child_name = os.path.basename(child_path).strip()
            deps.add(child_name)
    return deps
