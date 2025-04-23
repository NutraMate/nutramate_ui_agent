"""Decorators."""

import logging
from collections.abc import Callable
from typing import ParamSpec, TypeVar, cast

from solara.routing import Router

from nutramate_ui_agent.utils.constants import ERROR_URL

__all__ = ["handle_error"]

T = TypeVar("T")
P = ParamSpec("P")


def handle_error(*, router: Router) -> Callable[[Callable[P, T]], Callable[P, T]]:
    """Decorate a function such that unhandled exceptions are caught and
    routed to the error page.

    :param router: Solara router
    :return: Decorated function
    """

    def decorator(func: Callable[P, T]) -> Callable[P, T]:
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            try:
                return func(*args, **kwargs)
            except Exception:
                logger = logging.getLogger(func.__name__)

                logger.exception("Unhandled exception in '%s'", func.__name__)
                router.push(ERROR_URL)

                # Return value will be ignored because of the redirection
                return cast("T", None)

        return wrapper

    return decorator
