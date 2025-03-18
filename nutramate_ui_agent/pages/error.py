"""Error page."""

import solara

from utils.themes import Color


@solara.component
def Page() -> None:
    """Error page."""
    with solara.Column(
        gap="5rem",
        align="center",
        style={"justify-content": "center", "height": "100%"},
    ):
        solara.Text(
            "Oops! Something went wrong :(",
            style={
                "font-size": "3rem",
                "font-weight": "bold",
                "color": Color.primary,
            },
        )

        with solara.Link("/"):
            solara.Button(
                "Go Home",
                color=Color.primary,
                outlined=True,
                x_large=True,
            )
