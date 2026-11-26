"""A minimal Thing for trying server-specified tabs."""

import labthings_fastapi as lt

from openflexure_microscope_server import ui
from openflexure_microscope_server.things import OFMThing


class DummyThing(OFMThing):
    """Display a simple tab without hardware dependencies."""

    tab_description: ui.TabDescription = lt.property(
        default=ui.TabDescription(title="Dummy", icon="science"), readonly=True
    )

    @lt.endpoint("get", "tab_ui", responses=ui.WEBAPP_TAB_RESPONSE)
    def tab_ui(self) -> ui.TabUI:
        """Return the UI specification for the dummy tab."""
        return ui.TabUI(
            elements=ui.UIElementList(
                [ui.TextBlock(text="The Dummy Thing tab is rendering.")]
            ),
            iframe_url="https://openflexure.org",
        )
