"""Decorators."""

import asyncio
import functools
import inspect
import logging
from collections.abc import Callable, Coroutine
from pathlib import Path
from threading import Thread
from typing import Any, ParamSpec, TypeVar, cast, get_type_hints

import reacton
import solara
from solara.routing import Router

from nutramate_ui_agent.api.exceptions import UnauthorizedError
from nutramate_ui_agent.utils import is_local, is_testing
from nutramate_ui_agent.utils.constants import (
    ERROR_URL,
    INIT_URL,
    SIGN_IN_URL,
)

__all__ = ["component", "page", "sync"]

_T = TypeVar("_T", bound=None)
T = TypeVar("T")
P = ParamSpec("P")


def _is_testing() -> bool:
    return is_testing()


def handle_error(router: Router) -> Callable[[Callable[P, T]], Callable[P, T]]:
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
            except UnauthorizedError:
                router.push(SIGN_IN_URL)
            except Exception:
                logger.exception("Unhandled exception in '%s'", func.__name__)
                router.push(ERROR_URL)

            # Return value will be ignored because of the redirection
            return cast("T", None)

        return wrapper

    return decorator


def page(
    *,
    is_login_required: bool = True,
) -> Callable[[Callable[..., _T]], Callable[..., reacton.core.Element[_T]]]:
    """Decorate a function as a Solara page component with additional features.

    :param is_login_required: If True, redirect to sign-in page if not logged in
    """

    def decorator(func: Callable[..., _T]) -> Callable[..., reacton.core.Element[_T]]:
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
        def wrapper(*args: str, **kwargs: str) -> _T:
            router = solara.use_router()

            @handle_error(router)
            @functools.wraps(func)
            def inner(*args: str, **kwargs: str) -> _T:
                from nutramate_ui_agent.api.auth import is_logged_in

                if is_login_required and not is_logged_in() and not is_testing():
                    router.push(SIGN_IN_URL)
                    return cast("_T", None)

                from nutramate_ui_agent.scripts.init import is_initialized

                if (
                    router.path not in (INIT_URL, ERROR_URL)
                    and not is_initialized()
                    and not _is_testing()
                    and not is_local()
                ):
                    router.push(INIT_URL)
                    return cast("_T", None)

                return func(*args, **kwargs)

            return inner(*args, **kwargs)

        return wrapper  # pyright: ignore[reportUnknownVariableType]

    return decorator


def component(
    func: Callable[P, _T],
) -> Callable[P, reacton.core.Element[_T]]:
    """Decorate a function as a Solara component with additional features."""
    if func.__name__ == "Page":
        raise ValueError("For Page component, use `page` decorator instead")

    @solara.component
    @functools.wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> _T:
        router = solara.use_router()

        @handle_error(router)
        @functools.wraps(func)
        def inner(*args: P.args, **kwargs: P.kwargs) -> _T:
            return func(*args, **kwargs)

        return inner(*args, **kwargs)

    return wrapper  # pyright: ignore[reportUnknownVariableType]


def component_vue(
    vue_path: str,
) -> Callable[[Callable[P, None]], Callable[P, reacton.core.Element[None]]]:
    """Decorate a function as a Solara component with an associated Vue component.

    This is a variation of `solara.component_vue` that allows the Vue component to be
    loaded relative to the path of the function being decorated.

    :param vue_path: The path to the Vue component, relative to the path of the function
    being decorated.

    :return: A decorator that takes a function and returns a Solara component.
    """

    @functools.wraps(component_vue)
    def wrapper(func: Callable[P, None]) -> Callable[P, reacton.core.Element[None]]:
        file_path = inspect.getfile(func)

        return solara.component_vue(str(Path(file_path).parent / vue_path))(func)  # pyright: ignore[reportUnknownVariableType]

    return wrapper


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
