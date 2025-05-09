"""Hooks to make async functions synchronous."""

import functools
import time
from collections.abc import Awaitable, Callable
from typing import ParamSpec, TypeVar, cast

import solara.lab

__all__ = ["use_sync"]

P = ParamSpec("P")
T = TypeVar("T")


def use_sync(func: Callable[P, Awaitable[T]]) -> Callable[P, T]:
    """Wrap an async function into a sync function.

    When the returned function is called, it will start the task if it is not running.

    The returned function starts the task when called.

    :param func: The async function to wrap
    :return: A sync function that starts the task
    """
    is_running = solara.use_reactive(value=False)
    exception = solara.use_reactive(cast("Exception | None", None))

    args = solara.use_reactive(cast("object | None", None))
    kwargs = solara.use_reactive(cast("dict[str, object] | None", None))

    async def target() -> T | None:
        if not is_running.value:
            return None

        if args.value is None or kwargs.value is None:
            raise RuntimeError(
                "target() cannot be started without setting args.value and kwargs.value"
            )

        try:
            return await func(*args.value, **kwargs.value)  # pyright: ignore[reportCallIssue]
        except Exception as e:  # noqa: BLE001
            exception.value = e
        finally:
            is_running.value = False

    task = solara.lab.use_task(target, dependencies=[is_running.value])

    @functools.wraps(func)
    def wrapper(*a: P.args, **k: P.kwargs) -> T:
        args.value = a
        kwargs.value = k

        if not is_running.value:
            is_running.value = True

        while not task.finished and exception.value is None:
            time.sleep(0.1)

        e = exception.value

        is_running.value = False
        exception.value = None
        args.value = None
        kwargs.value = None

        if e is not None:
            raise e

        return cast("T", task.result)

    return wrapper
