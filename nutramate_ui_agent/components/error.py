"""Error component."""

import solara

from nutramate_ui_agent.utils import flatten_style
from nutramate_ui_agent.utils.decorators import component
from nutramate_ui_agent.utils.themes import Color

__all__ = [
    "Error",
]


@component
def Error(status_code: int, message: str) -> None:
    """Error component."""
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
            unsafe_innerHTML=str(status_code),
            style=flatten_style(
                {
                    "font-size": "10rem",
                    "line-height": "80%",
                    "font-weight": "bold",
                    "color": Color.primary,
                }
            ),
        )

        solara.Text(message, style={"font-size": "1.5rem"})

        with solara.Link("/"):
            solara.Button("Go Home", color=Color.primary, outlined=True, x_large=True)
