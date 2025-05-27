"""Command module."""

import asyncio
import functools
import inspect
import logging
import time
from collections.abc import Callable
from datetime import timedelta
from typing import (
    Generic,
    Literal,
    TypedDict,
    TypeVar,
    override,
)
from uuid import uuid4

from nutramate_ui_agent.utils import is_local, is_testing
from nutramate_ui_agent.utils.decorators import sync

__all__ = ["Command", "command"]

T = TypeVar("T")

logger = logging.getLogger(__name__)


def _is_testing() -> bool:
    return is_testing() or is_local()


class CommandJson(TypedDict):
    """JSON-serialized command."""

    jsonrpc: Literal["2.0"]
    method: str
    params: dict[str, object]
    id: str | int | None


class Command(Generic[T]):
    """A JSON-serializable command."""

    @override
    def __init__(self, func: Callable[..., T], *args: object, **kwargs: object) -> None:
        """Initialize a Command object.

        :param func: The function that provides the command interface.
        :param args: Positional arguments to pass to the command.
        :param kwargs: Keyword arguments to pass to the command.
        """
        super().__init__()
        self._id = str(uuid4())
        self._func = func
        self._args = args
        self._kwargs = kwargs

    @property
    def id(self) -> str:
        """Get the command ID."""
        return self._id

    def to_json(self) -> CommandJson:
        """Serialize this command into a JSON-serializable object.

        :return: A JSON-serializable object with the command name and arguments.
        """
        sig = inspect.signature(self._func)
        bound = sig.bind(*self._args, **self._kwargs)

        return {
            "jsonrpc": "2.0",
            "method": self._func.__name__.lstrip("_"),
            "params": {k: v for k, v in bound.arguments.items() if k != "self"},
            "id": self.id,
        }


def command(
    timeout: timedelta | None = None,
) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """Decorate a function as a command that can be executed by a client.
    The command is wrapped and can be executed synchronously
    depending on the testing environment. In a testing environment, the
    actual function is executed directly.
    Otherwise, it is wrapped to execute the command via a client
    obtained from the ClientHub.

    :param timeout: The timeout for the command execution.
    If not provided, it will time out after 5 seconds.
    :return: The decorator function.
    """
    if timeout is None:
        timeout = timedelta(seconds=5)

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @functools.wraps(func)
        @sync
        async def wrapper(*args: object, **kwargs: object) -> T:
            if _is_testing():
                return func(*args, **kwargs)
            from nutramate_ui_agent.api.rpc import ClientHub
            from nutramate_ui_agent.scripts.init import get_client_id

            hub = await ClientHub.get_instance()
            client_id = get_client_id()
            client = await hub.get(client_id)

            logger.info(
                "Executing command for client '%s': %s(%s, %s)",
                client_id,
                func.__name__,
                args,
                kwargs,
            )
            start = time.time()

            try:
                result = await asyncio.wait_for(
                    client.execute(Command(func, *args, **kwargs)),
                    timeout=timeout.total_seconds(),
                )
            except TimeoutError:
                logger.exception(
                    "Command '%s' timed out for client '%s'", func.__name__, client_id
                )
                raise
            except Exception:
                logger.exception(
                    "Command '%s' failed for client '%s'", func.__name__, client_id
                )
                raise
            else:
                logger.info(
                    "Command '%s' executed in %.2f seconds for client '%s'",
                    func.__name__,
                    time.time() - start,
                    client_id,
                )

            return result

        return wrapper

    return decorator
