"""Page to handle 404 errors."""

import solara

import components
from utils import Color


@components.component
def Page() -> None:
    """Page to handle 404 errors."""
    with solara.Column(
        gap="1rem",
        align="center",
        style={
            "justify-content": "center",
            "height": "100%",
        },
    ):
        solara.HTML(
            tag="h1",
            unsafe_innerHTML="404",
            style={
                "font-size": "10rem",
                "line-height": "80%",
                "font-weight": "bold",
                "color": Color.primary,
            },
        )

        solara.Text("Oops! Something is missing :(", style={"font-size": "1.5rem"})

        with solara.Link("/"):
            solara.Button("Go Home", color=Color.primary, outlined=True, x_large=True)
