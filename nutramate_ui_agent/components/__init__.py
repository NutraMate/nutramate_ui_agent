"""Components for the application."""

import functools
from collections.abc import Callable
from typing import TypeVar

import solara
from reacton.core import Element

from nutramate_ui_agent.utils import handle_error

__all__ = [
    "component",
]

T = TypeVar("T", bound=None)


def component(
    func: Callable[..., T],
) -> Callable[..., Element[T]]:
    """Decorate a function as a Solara component with additional features."""

    @solara.component
    def wrapper(*args: str, **kwargs: str) -> T:
        router = solara.use_router()

        @handle_error(router=router)
        @functools.wraps(func)
        def inner(*args: str, **kwargs: str) -> T:
            return func(*args, **kwargs)

        return inner(*args, **kwargs)

    return wrapper


# ruff: noqa: E402

from .error import *
from .head import *
from .inputs import *
from .outputs import *
