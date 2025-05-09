"""Command module."""

import functools
import inspect
from collections.abc import Awaitable, Callable
from typing import (
    Generic,
    Literal,
    TypedDict,
    TypeVar,
    override,
)

from nutramate_ui_agent.api.session import client_id

__all__ = ["Command", "command"]

T = TypeVar("T")


class CommandJson(TypedDict):
    """JSON-serialized command."""

    type: Literal["command"]
    command: str
    arguments: dict[str, object]


class Command(Generic[T]):
    """A JSON-serializable command."""

    @override
    def __init__(
        self, func: Callable[..., Awaitable[T]], *args: object, **kwargs: object
    ) -> None:
        """Initialize a Command object.

        :param func: The function that provides the command interface.
        :param args: Positional arguments to pass to the command.
        :param kwargs: Keyword arguments to pass to the command.
        """
        super().__init__()
        self._func = func
        self._args = args
        self._kwargs = kwargs

    def to_json(self) -> CommandJson:
        """Serialize this command into a JSON-serializable object.

        :return: A JSON-serializable object with the command name and arguments.
        """
        sig = inspect.signature(self._func)
        bound = sig.bind(*self._args, **self._kwargs)

        return {
            "type": "command",
            "command": self._func.__name__.lstrip("_"),
            "arguments": {k: v for k, v in bound.arguments.items() if k != "self"},
        }


def command(func: Callable[..., Awaitable[T]]) -> Callable[..., Awaitable[T]]:
    """Decorate a function as a command."""

    @functools.wraps(func)
    async def wrapper(*args: object, **kwargs: object) -> T:
        from nutramate_ui_agent.api.agent import AgentHub

        hub = await AgentHub.get_instance()

        agent = await hub.get(client_id.value)
        return await agent.execute(Command(func, *args, **kwargs))

    return wrapper
