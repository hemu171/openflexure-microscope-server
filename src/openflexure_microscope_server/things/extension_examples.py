"""A minimal Thing for trying server-specified tabs."""

import labthings_fastapi as lt

from openflexure_microscope_server import ui
from openflexure_microscope_server.things import OFMThing


class PlainThing(OFMThing):
    """Display a simple tab without hardware dependencies."""

    tab_description: ui.TabDescription = lt.property(
        default=ui.TabDescription(title="Plain", icon="science"), readonly=True
    )

    @lt.endpoint("get", "tab_ui", responses=ui.WEBAPP_TAB_RESPONSE)
    def tab_ui(self) -> ui.PlainTabSpec:
        """Return the UI specification for the plain tab in the webapp."""
        return ui.PlainTabSpec(
            ui_elements=ui.UIElementList([ui.TextBlock(text="Hello World")])
        )


class SidebarThing(OFMThing):
    """Display a sidebar tab without hardware dependencies."""

    tab_description: ui.TabDescription = lt.property(
        default=ui.TabDescription(title="Sidebar", icon="science"), readonly=True
    )

    @lt.endpoint("get", "tab_ui", responses=ui.WEBAPP_TAB_RESPONSE)
    def tab_ui(self) -> ui.SidebarTabSpec:
        """Return the UI specification for the sidebar tab in the webapp."""
        return ui.SidebarTabSpec(
            ui_elements_sidebar=ui.UIElementList([ui.TextBlock(text="Hello Sidebar")]),
            ui_elements_main=ui.UIElementList([ui.TextBlock(text="Hello Main")]),
        )
