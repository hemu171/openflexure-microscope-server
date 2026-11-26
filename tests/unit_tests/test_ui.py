"""Testing the server specified user interface."""

import os

import pytest

from openflexure_microscope_server import ui

from ..shared_utils.md_test_cases import find_test_cases

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
HTML_SANITISATION_TEST_FILE = os.path.join(
    THIS_DIR, "data", "html_sanitisation_test_cases.md"
)
HTML_SANITISATION_TEST_CASES = find_test_cases(HTML_SANITISATION_TEST_FILE, "html")


def test_tab_ui_defaults_to_stream_without_sidebar():
    """An empty tab serialises with no sidebar and the default stream view."""
    assert ui.TabUI().model_dump(mode="json") == {
        "elements": [],
        "iframe_url": None,
    }


def test_tab_ui_serialises_iframe_and_recursive_controls():
    """Iframe tabs can also supply nested sidebar controls as plain JSON."""
    tab = ui.TabUI(
        elements=ui.UIElementList(
            [
                ui.Accordion(
                    title="Details",
                    children=ui.UIElementList([ui.TextBlock(text="Hello")]),
                )
            ]
        ),
        iframe_url="/demo",
    )
    result = tab.model_dump(mode="json")
    assert result["iframe_url"] == "/demo"
    assert result["elements"][0]["children"][0]["text"] == "Hello"


@pytest.mark.parametrize("test_case", HTML_SANITISATION_TEST_CASES)
def test_html_block_sanitises(test_case):
    """Check each case in the test case file sanitises as expected."""
    sanitised = ui.sanitise_html(test_case.input_code).strip()
    assert sanitised == test_case.result_code, (
        f"Test case: '{test_case.title}': Input code doesn't sanitise as expected."
    )
