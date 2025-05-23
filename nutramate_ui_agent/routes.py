"""Define routes."""

from collections.abc import Callable
from types import ModuleType

from solara import Route

from nutramate_ui_agent.components import Component
from nutramate_ui_agent.pages import (
    Layout,
    a_index,
    error,
    init,
    not_found,
    sign_in,
    work,
)

__all__ = ["routes"]


def get_route(
    module: ModuleType, *, layout: Callable[..., Component] | None = None
) -> Route:
    return Route(
        module.__name__.split(".")[-1].replace("_", "-"),
        module=module,
        label="NutraMate AI",
        layout=layout,
    )


routes = [
    Route("/", module=a_index, layout=Layout),
    get_route(error),
    get_route(init),
    get_route(not_found),
    get_route(sign_in),
    get_route(work),
]
