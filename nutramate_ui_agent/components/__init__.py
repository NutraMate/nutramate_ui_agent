"""Components for the application."""

# pyright: reportImportCycles=none

import functools
from collections.abc import Callable
from typing import ParamSpec, TypeVar, get_type_hints

import reacton.core
import solara

from nutramate_ui_agent.utils.decorators import handle_error

__all__ = [
    "Component",
    "component",
    "page",
]

Component = solara.Element[None]

T = TypeVar("T", bound=None)
P = ParamSpec("P")

"""
Python 3.13 doesn't support enforcing a certain type for *args and **kwargs (sigh).
For Page(), its arguments must be str, but static type checker cannot check that.

When the python supports this feature in the future,
replace ... inside Callable[] with something else that can enforce this.

Then remove the dynamic type checking inside the page decorator.
"""


def page(
    *,
    is_login_required: bool = True,  # noqa: ARG001
) -> Callable[[Callable[..., T]], Callable[..., reacton.core.Element[T]]]:
    """Decorate a function as a Solara page component with additional features.

    :param is_login_required: If True, redirect to sign-in page if not logged in
    """

    def decorator(func: Callable[..., T]) -> Callable[..., reacton.core.Element[T]]:
        for param, type_hint in get_type_hints(func).items():
            if param == "return":
                continue

            if type_hint is not str:
                raise TypeError(
                    "Page function must have str type hints for all arguments. "
                    f"Got {type_hint} for {param}"
                )

        @solara.component
        @functools.wraps(func)
        def wrapper(*args: str, **kwargs: str) -> T:
            router = solara.use_router()

            @handle_error(router=router)
            @functools.wraps(func)
            def inner(*args: str, **kwargs: str) -> T:
                # ruff: noqa: ERA001 - Temporary disable auth system

                # if is_login_required and not Token().is_logged_in:
                #     logger = logging.getLogger(func.__name__)

                #     logger.info("Redirecting to '%s'", SIGN_IN_URL)
                #     router.push(SIGN_IN_URL)
                #     return cast("T", None)

                return func(*args, **kwargs)

            return inner(*args, **kwargs)

        return wrapper  # pyright: ignore[reportUnknownVariableType]

    return decorator


def component(
    func: Callable[P, T],
) -> Callable[P, reacton.core.Element[T]]:
    """Decorate a function as a Solara component with additional features."""
    if func.__name__ == "Page":
        raise ValueError("For Page component, use `page` decorator instead")

    @solara.component
    @functools.wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
        router = solara.use_router()

        @handle_error(router=router)
        @functools.wraps(func)
        def inner(*args: P.args, **kwargs: P.kwargs) -> T:
            return func(*args, **kwargs)

        return inner(*args, **kwargs)

    return wrapper  # pyright: ignore[reportUnknownVariableType]


# ruff: noqa: E402

from .error import *
from .head import *
from .inputs import *
from .outputs import *
