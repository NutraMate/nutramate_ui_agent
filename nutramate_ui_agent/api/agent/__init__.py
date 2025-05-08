"""Agent API."""

# pyright: reportImportCycles=none

import asyncio
import logging
from typing import (
    TYPE_CHECKING,
    ClassVar,
    Literal,
    Self,
    TypeVar,
    cast,
    override,
)

from fastapi import WebSocket
from pydantic import BaseModel

from nutramate_ui_agent.api.agent.file_system import FileSystem
from nutramate_ui_agent.api.exceptions import CommandError
from nutramate_ui_agent.api.session import client_id

T = TypeVar("T")

__all__ = ["AgentHub"]

if TYPE_CHECKING:
    from nutramate_ui_agent.api.agent.command import Command


MessageType = Literal["response", "error"]


class AgentError(BaseModel):
    """An error from an agent."""

    type: MessageType
    message: str
    traceback: str


class AgentResponse(BaseModel):
    """A response from an agent."""

    type: MessageType
    status: str
    result: object
    error: AgentError | None = None


class Agent:
    """An agent to send messages via a websocket."""

    @override
    def __init__(self, id: str, websocket: WebSocket) -> None:
        super().__init__()
        self._id = id
        self._websocket = websocket
        self._file_system = FileSystem(self)

    @property
    def id(self) -> str:
        """Get the id of the agent."""
        return self._id

    @property
    def file_system(self) -> FileSystem:
        """Get the file system of the agent."""
        return self._file_system

    async def execute(self, command: "Command[T]") -> T:
        """Execute a command on the agent.

        :param command: The command to send to the agent.
        :raises CommandError: If the agent encounters an error.
        :return: The result of the command.
        """
        await self._websocket.send_json(command.to_json())

        response = AgentResponse.model_validate(await self._websocket.receive_json())

        if response.error is not None:
            raise CommandError(
                f"Error from agent '{self._id}':\n"
                f"{response.error.message}\n"
                f"{response.error.traceback}"
            )

        return cast("T", response.result)

    async def close(self) -> None:
        """Close the connection to the agent."""
        await self._websocket.close()


class AgentHub:
    """A hub for agents."""

    _instance = None
    _lock = asyncio.Lock()
    _agents: ClassVar[dict[str, Agent]] = {}

    @override
    def __init__(self) -> None:
        if AgentHub._instance is not None:
            raise RuntimeError("Use get_instance() instead of instantiating directly.")

        super().__init__()
        self.logger = logging.getLogger(__name__)

        self.logger.info("Agent Hub initialized.")

    @classmethod
    async def get_instance(cls) -> Self:
        """Get the singleton instance of the class."""
        if cls._instance is not None:
            return cls._instance

        async with cls._lock:
            if cls._instance is None:
                cls._instance = cls()

        return cls._instance

    async def get(self, agent_id: str) -> Agent:
        """Get an agent from the hub.

        :param agent_id: The id of the agent to get.
        :raises ValueError: If the agent is not registered with the hub.
        """
        async with self._lock:
            if agent_id not in self._agents:
                raise ValueError(f"Agent '{agent_id}' is not registered.")

            return self._agents[agent_id]

    async def add(self, agent_id: str, websocket: WebSocket) -> None:
        """Add an agent to the hub.

        :param agent_id: The id of the agent to add.
        :param websocket: The websocket of the agent.
        :raises ValueError: If the agent is already registered with the hub.
        """
        async with self._lock:
            if agent_id in self._agents:
                raise ValueError(f"Agent '{agent_id}' is already registered.")

            self._agents[agent_id] = Agent(agent_id, websocket)
            self.logger.info("Agent '%s' registered.", agent_id)

    async def remove(self, agent_id: str, *, close_connection: bool = True) -> None:
        """Remove an agent from the hub.

        :param agent_id: The id of the agent to remove.
        :param close_connection: Whether to close the connection to the agent.
        :raises ValueError: If the agent is not registered with the hub.
        """
        async with self._lock:
            if agent_id not in self._agents:
                raise ValueError(f"Agent '{agent_id}' is not registered.")

            if close_connection:
                await self._agents[agent_id].close()

            del self._agents[agent_id]
            self.logger.info("Agent '%s' unregistered.", agent_id)


async def get_agent() -> Agent:
    """Get the agent associated with the current client id."""
    hub = await AgentHub.get_instance()

    return await hub.get(client_id.value)
