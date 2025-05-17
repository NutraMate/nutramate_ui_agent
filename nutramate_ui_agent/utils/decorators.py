"""Decorators."""

import asyncio
import functools
from collections.abc import Callable, Coroutine
from threading import Thread
from typing import Any, ParamSpec, TypeVar, cast, get_type_hints

import reacton
import solara

from nutramate_ui_agent.hooks import use_handle_error
from nutramate_ui_agent.utils import is_testing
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

            @use_handle_error
            @functools.wraps(func)
            def inner(*args: str, **kwargs: str) -> _T:
                from nutramate_ui_agent.api.auth import is_logged_in
                from nutramate_ui_agent.scripts.init import is_initialized

                # if (
                #     router.path not in (INIT_URL, ERROR_URL)
                #     and not is_initialized()
                #     and not _is_testing()
                # ):
                #     router.push(INIT_URL)
                #     return cast("_T", None)

                if is_login_required and not is_logged_in() and not is_testing():
                    router.push(SIGN_IN_URL)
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
        @use_handle_error
        @functools.wraps(func)
        def inner(*args: P.args, **kwargs: P.kwargs) -> _T:
            return func(*args, **kwargs)

        return inner(*args, **kwargs)

    return wrapper  # pyright: ignore[reportUnknownVariableType]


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
