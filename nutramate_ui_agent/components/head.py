"""Components related to the "head" tag of the page."""

import solara
from reacton.core import Element

from nutramate_ui_agent import components

__all__ = [
    "Head",
]


@components.component
def Head(children: list[Element[None]] | None = None) -> None:
    """Manage the "head" tag of the page."""
    with solara.Div(style={"display": "none"}):
        solara.Head(children)  # pyright: ignore[reportArgumentType]
