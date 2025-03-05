"""Pages to manage all prescriptions."""

import solara
from reacton import ipyvuetify as rv

import components
from utils.themes import Color, Style


@solara.component
def Page() -> None:
    """Page to manage all prescriptions."""
    with solara.Row(
        gap=Style.gap,
        style={
            "width": "100%",
            "height": "100%",
        },
    ):
        with solara.Link("form/123"):
            solara.Button("Go to Form")

        with solara.Column(
            style={
                "width": "100%",
            }
        ):
            solara.Button("Add Work")
            with solara.Div():
                components.InputText("Work Name")

        with (
            components.Section(),
        ):
            components.DataTable(
                headers=["Name", "Number of Documents", "Updated At"],
                rows=[
                    [solara.Button("Work 1"), 2, "2023-01-01"],
                ]
                * 20,
            )
