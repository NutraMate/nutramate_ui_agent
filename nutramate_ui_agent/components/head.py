"""Components related to the "head" tag of the page."""

import components
import solara

__all__ = [
    "Head",
]


@components.component
def Head(children: list[solara.Element]) -> None:
    """Manage the "head" tag of the page."""
    with solara.Div(style={"display": "none"}):
        solara.Head(children)
