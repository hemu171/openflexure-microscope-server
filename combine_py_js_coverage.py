#! /usr/bin/env python3

"""Combine the unit test coverage for Python and Javascript."""

import json
import os
import xml.etree.ElementTree as ET


def main() -> None:
    """Read and combine the python and javascript coverage."""
    tree = ET.parse("coverage.xml")
    root = tree.getroot()
    # Note pytest calls it "lines" but it is statements.
    python_statements, python_statements_covered = (
        int(root.get("lines-valid")),
        int(root.get("lines-covered")),
    )

    print(
        f"Python has {python_statements} statements where {python_statements_covered} "
        "are covered."
    )

    js_json_file = os.path.join("webapp", "coverage", "coverage-summary.json")
    with open(js_json_file, "r") as f_obj:
        js_coverage_data = json.load(f_obj)
    js_statements = js_coverage_data["total"]["statements"]["total"]
    js_statements_covered = js_coverage_data["total"]["statements"]["covered"]

    print(
        f"Javascript has {js_statements} statements where {js_statements_covered} "
        "are covered."
    )

    total_statements = js_statements + python_statements
    total_statements_covered = js_statements_covered + python_statements_covered

    print(
        f"Grand total: {total_statements} statements where {total_statements_covered} "
        "are covered."
    )

    coverage = 100 * total_statements_covered / total_statements

    print(f"Combined coverage: {coverage:0.2f}%")


if __name__ == "__main__":
    main()
