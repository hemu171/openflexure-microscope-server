"""A minimal Thing for trying server-specified tabs."""

import labthings_fastapi as lt

from openflexure_microscope_server import ui
from openflexure_microscope_server.things import OFMThing


class IFrameThing(OFMThing):
    """Display a simple tab without hardware dependencies."""

    iframe_url: str = lt.property(default="https://openflexure.org")
    """The URL displayed in the tab's main area."""

    tab_description: ui.TabDescription = lt.property(
        default=ui.TabDescription(title="IFrame", icon="science"), readonly=True
    )

    @lt.endpoint("get", "tab_ui", responses=ui.WEBAPP_TAB_RESPONSE)
    def tab_ui(self) -> ui.TabUI:
        """Return the UI specification for the IFrame tab."""
        return ui.TabUI(
            iframe_url=self.iframe_url,
        )


class IFrameWithSidebarThing(IFrameThing):
    """Display a simple tab and sidebar without hardware dependencies."""

    tab_description: ui.TabDescription = lt.property(
        default=ui.TabDescription(title="IFrameWithSidebar", icon="science"),
        readonly=True,
    )

    @lt.endpoint("get", "tab_ui", responses=ui.WEBAPP_TAB_RESPONSE)
    def tab_ui(self) -> ui.TabUI:
        """Return the UI specification for the IFrame tab."""
        return ui.TabUI(
            elements=ui.UIElementList(
                [
                    ui.TextBlock(
                        text="The IFrame With Sidebar Thing tab is rendering."
                    ),
                    ui.property_control_for(self, "iframe_url", label="Iframe URL")
                ]
            ),
            iframe_url=self.iframe_url,
        )
