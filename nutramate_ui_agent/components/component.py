"""Component decorators."""

import logging
from collections.abc import Callable
from typing import TypeVar

import solara

T = TypeVar("T")

logger = logging.getLogger(__name__)


def component(func: Callable[..., T]) -> Callable[..., T]:
    """Decorate a function as a Solara component with an additional features."""

    @solara.component
    def wrapper(*args: str, **kwargs: str) -> T:
        router = solara.use_router()

        try:
            func(*args, **kwargs)
        except Exception:
            logger.exception("")
            router.push("/error")

    return wrapper


__all__ = [
    "component",
]
