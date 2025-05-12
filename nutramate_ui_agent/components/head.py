"""Components related to the "head" tag of the page."""

import solara

from nutramate_ui_agent.components import Component
from nutramate_ui_agent.utils.decorators import component

__all__ = [
    "Head",
]


@component
def Head(children: list[Component] | None = None) -> None:
    """Manage the "head" tag of the page."""
    with solara.Div(style={"display": "none"}):
        solara.Head(children)  # pyright: ignore[reportArgumentType]
