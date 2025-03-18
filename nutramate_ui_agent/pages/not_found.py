"""Page to handle 404 errors."""

import solara

from utils import Color


@solara.component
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
                "padding": "0",
            },
        )

        solara.Text("Oops! Something is missing", style={"font-size": "1.5rem"})

        with solara.Link("/"):
            solara.Button("Go Home", color=Color.primary, outlined=True, large=True)
