"""Components for the application."""

import logging
from collections.abc import Callable

import solara

logger = logging.getLogger(__name__)


def component(
    func: Callable[..., None],
) -> Callable[..., solara.Element]:
    """Decorate a function as a Solara component with an additional features."""

    @solara.component
    def wrapper(*args: str, **kwargs: str) -> None:
        router = solara.use_router()

        try:
            func(*args, **kwargs)
        except Exception:
            from utils.constants import ERROR_URL

            logger.exception("")
            router.push(ERROR_URL)

    return wrapper


# ruff: noqa: E402

from .error import *
from .head import *
from .inputs import *
from .outputs import *
