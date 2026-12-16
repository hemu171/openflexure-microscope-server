"""Minimal Things for testing server-specified tabs."""

import labthings_fastapi as lt

from openflexure_microscope_server import ui
from openflexure_microscope_server.things import OFMThing


class PlainThing(OFMThing):
    """Display a simple tab without hardware dependencies."""

    tab_description: ui.TabDescription = lt.property(
        default=ui.TabDescription(title="Plain", icon="science", path="/plain"),
        readonly=True,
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
        default=ui.TabDescription(title="Sidebar", icon="science", path="/sidebar"),
        readonly=True,
    )

    @lt.endpoint("get", "tab_ui", responses=ui.WEBAPP_TAB_RESPONSE)
    def tab_ui(self) -> ui.SidebarTabSpec:
        """Return the UI specification for the sidebar tab in the webapp."""
        return ui.SidebarTabSpec(
            ui_elements_sidebar=ui.UIElementList([ui.TextBlock(text="Hello Sidebar")]),
            ui_elements_main=ui.UIElementList([ui.TextBlock(text="Hello Main")]),
        )


class ActionLogThing(OFMThing):
    """Display a sidebar tab with an action log display."""

    tab_description: ui.TabDescription = lt.property(
        default=ui.TabDescription(
            title="Action Log", icon="science", path="/action_log"
        ),
        readonly=True,
    )

    @lt.endpoint("get", "tab_ui", responses=ui.WEBAPP_TAB_RESPONSE)
    def tab_ui(self) -> ui.SidebarTabSpec:
        """Return the UI specification for the sidebar tab in the webapp."""
        return ui.SidebarTabSpec(
            ui_elements_sidebar=ui.UIElementList([ui.TextBlock(text="Hello Sidebar")]),
            ui_elements_main=ui.UIElementList(
                [
                    ui.Container(
                        css_class="uk-card uk-card-default uk-card-body uk-margin",
                        children=ui.UIElementList(
                            [
                                ui.TextBlock(
                                    text="Do some sort of action and see the log below"
                                ),
                                ui.action_button_with_log_for(
                                    self,
                                    "test_action",
                                    submit_label="Test Action",
                                    can_terminate=True,
                                    requires_confirmation=False,
                                    submit_data={"name": "example"},
                                ),
                            ]
                        ),
                    )
                ]
            ),
        )

    @lt.action
    def test_action(self, name: str | None = None) -> None:
        """A test action that does nothing."""
        self.logger.info("Test action called with name: %s", name)


class MiniStreamDisplaySidebar(OFMThing):
    """Display a sidebar tab with a mini stream display."""

    tab_description: ui.TabDescription = lt.property(
        default=ui.TabDescription(
            title="Mini Stream Display With Sidebar",
            icon="science",
            path="/mini_stream_display_with_sidebar",
        ),
        readonly=True,
    )

    @lt.endpoint("get", "tab_ui", responses=ui.WEBAPP_TAB_RESPONSE)
    def tab_ui(self) -> ui.SidebarTabSpec:
        """Return the UI specification for the sidebar tab in the webapp."""
        return ui.SidebarTabSpec(
            ui_elements_sidebar=ui.UIElementList(
                [
                    ui.TextBlock(text="Mini stream in sidebar."),
                    ui.MiniStreamDisplay(
                        stream_id="test_stream",
                    ),
                ]
            ),
            ui_elements_main=ui.UIElementList(
                [
                    ui.TextBlock(text="Mini stream in main tab."),
                    ui.Container(
                        css_class="uk-width-medium",
                        children=ui.UIElementList(
                            [
                                ui.MiniStreamDisplay(stream_id="test_stream"),
                            ]
                        ),
                    ),
                ]
            ),
        )


class MiniStreamDisplayPlain(OFMThing):
    """Display a plain tab with a mini stream display."""

    tab_description: ui.TabDescription = lt.property(
        default=ui.TabDescription(
            title="Mini Stream Display Plain",
            icon="science",
            path="/mini_stream_display_plain",
        ),
        readonly=True,
    )

    @lt.endpoint("get", "tab_ui", responses=ui.WEBAPP_TAB_RESPONSE)
    def tab_ui(self) -> ui.PlainTabSpec:
        """Return the UI specification for the plain tab in the webapp."""
        return ui.PlainTabSpec(
            ui_elements=ui.UIElementList(
                [
                    ui.TextBlock(text="Mini stream in plain tab."),
                    ui.Container(
                        css_class="uk-width-medium",
                        children=ui.UIElementList(
                            [
                                ui.MiniStreamDisplay(stream_id="test_stream"),
                            ]
                        ),
                    ),
                ]
            ),
        )


class StreamDisplaySidebar(OFMThing):
    """Display a sidebar tab with a stream display."""

    tab_description: ui.TabDescription = lt.property(
        default=ui.TabDescription(
            title="Stream Display With Sidebar",
            icon="science",
            path="/stream_display_with_sidebar",
        ),
        readonly=True,
    )

    @lt.endpoint("get", "tab_ui", responses=ui.WEBAPP_TAB_RESPONSE)
    def tab_ui(self) -> ui.SidebarTabSpec:
        """Return the UI specification for the sidebar tab in the webapp."""
        return ui.SidebarTabSpec(
            ui_elements_sidebar=ui.UIElementList(
                [
                    ui.TextBlock(text="Stream display in main."),
                ]
            ),
            ui_elements_main=ui.StreamDisplay(),
        )


class StreamDisplayPlain(OFMThing):
    """Display a plain tab with a stream display."""

    tab_description: ui.TabDescription = lt.property(
        default=ui.TabDescription(
            title="Stream Display Plain",
            icon="science",
            path="/stream_display_plain",
        ),
        readonly=True,
    )

    @lt.endpoint("get", "tab_ui", responses=ui.WEBAPP_TAB_RESPONSE)
    def tab_ui(self) -> ui.PlainTabSpec:
        """Return the UI specification for the plain tab in the webapp."""
        return ui.PlainTabSpec()
