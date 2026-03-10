"""Analyses Vue components for complexity metrics."""

import re

# Patterns to detect logic blocks and tags for complexity scoring
LOGIC_PATTERNS = {
    "methods": re.compile(r"\bmethods\s*:\s*\{"),
    "computed": re.compile(r"\bcomputed\s*:\s*\{"),
    "watch": re.compile(r"\bwatch\s*:\s*\{"),
    "props": re.compile(r"\bprops\s*:\s*[\{\[]"),
    "data": re.compile(r"\bdata\s*(?::|\()"),
    "setup": re.compile(r"\bsetup\s*\("),
}

# Pattern to count HTML tags in the template for complexity scoring
TAG_PATTERN = re.compile(r"<[a-zA-Z0-9-]+")


def analyse(content: str, loc: int) -> int:
    """Analyses a Vue component's content to calculate a complexity score based on lines of code, logic blocks, and tags."""
    logic_score = sum(1 for p in LOGIC_PATTERNS.values() if p.search(content))
    tags_count = len(TAG_PATTERN.findall(content))
    score = round((loc / 100) + (logic_score * 2) + (tags_count / 20), 2)

    return {"loc": loc, "logic_blocks": logic_score, "tags": tags_count, "score": score}
