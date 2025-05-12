"""Decorators."""

import asyncio
import functools
import logging
from collections.abc import Callable, Coroutine
from threading import Thread
from typing import Any, ParamSpec, TypeVar, cast

from solara.routing import Router

from nutramate_ui_agent.api.exceptions import UnauthorizedError
from nutramate_ui_agent.utils.constants import ERROR_URL, SIGN_IN_URL

__all__ = ["handle_error", "sync"]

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
            logger = logging.getLogger(func.__name__)

            try:
                return func(*args, **kwargs)
            except UnauthorizedError as e:
                logger.info("Redirecting to '%s': '%s'", SIGN_IN_URL, type(e))
                router.push(SIGN_IN_URL)
            except Exception:
                logger.exception("Unhandled exception in '%s'", func.__name__)
                router.push(ERROR_URL)

            # Return value will be ignored because of the redirection
            return cast("T", None)

        return wrapper

    return decorator


def sync(func: Callable[P, Coroutine[Any, Any, T]]) -> Callable[P, T]:
    """Make an async function synchronous by running it in a separate thread.

    The returned function has the same signature as the original function, but
    it blocks until the async function returns.

    :param func: The async function to make synchronous
    :return: The synchronous version of the function
    """

    @functools.wraps(func)
    def wrapper(*a: P.args, **k: P.kwargs) -> T:
        result = cast("T", None)
        exception: Exception | None = None

        def target() -> None:
            nonlocal result
            nonlocal exception

            try:
                result = asyncio.run(func(*a, **k))
            except Exception as e:  # noqa: BLE001
                exception = e

        thread = Thread(target=target, name=f"Thread_{func.__name__}", daemon=True)
        thread.start()
        thread.join()

        if exception is not None:
            raise exception

        return result

    return wrapper
