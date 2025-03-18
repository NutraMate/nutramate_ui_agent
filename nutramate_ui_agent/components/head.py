"""Components related to the "head" tag of the page."""

import solara

import components


@components.component
def Head(children: list[solara.Element]) -> None:
    """Manage the "head" tag of the page."""
    with solara.Div(style={"display": "none"}):
        solara.Head(children)


__all__ = [
    "Head",
]
