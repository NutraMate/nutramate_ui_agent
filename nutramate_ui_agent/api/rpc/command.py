"""Command module."""

# pyright: reportImportCycles=none

import functools
import inspect
from collections.abc import Callable
from typing import (
    Generic,
    Literal,
    TypedDict,
    TypeVar,
    override,
)
from uuid import uuid4

from nutramate_ui_agent.utils import is_testing
from nutramate_ui_agent.utils.decorators import sync

__all__ = ["Command", "command"]

T = TypeVar("T")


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


def command(func: Callable[..., T]) -> Callable[..., T]:
    """Decorate a function as a command that can be executed by a client.

    The command is wrapped and can be executed synchronously
    depending on the testing environment. In a testing environment, the
    function is wrapped with the implementation of the function.
    Otherwise, it is wrapped to execute the command via a client
    obtained from the ClientHub.

    :param func: The function to decorate as a command.
    :return: The decorated function.
    """

    @functools.wraps(func)
    def test_wrapper(*args: object, **kwargs: object) -> T:
        return func(*args, **kwargs)

    if is_testing():
        return test_wrapper

    @functools.wraps(func)
    @sync
    async def wrapper(*args: object, **kwargs: object) -> T:
        from nutramate_ui_agent.api.rpc import ClientHub
        from nutramate_ui_agent.scripts.init import get_client_id

        hub = await ClientHub.get_instance()

        client = await hub.get(get_client_id())
        return await client.execute(Command(func, *args, **kwargs))

    return wrapper
