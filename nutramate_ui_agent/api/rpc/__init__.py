"""Agent API."""

# pyright: reportImportCycles=none

import asyncio
import logging
from collections.abc import Iterable
from enum import IntEnum
from typing import (
    ClassVar,
    Literal,
    NoReturn,
    Self,
    TypeVar,
    cast,
    override,
)

from fastapi import WebSocket
from pydantic import BaseModel, model_validator

from nutramate_ui_agent.api.rpc.command import Command
from nutramate_ui_agent.api.rpc.exceptions import (
    InternalError,
    InvalidParamsError,
    InvalidRequestError,
    MethodNotFoundError,
    ParseError,
    RPCError,
    ServerError,
)

T = TypeVar("T")

__all__ = ["ClientHub"]


class ErrorCode(IntEnum):
    PARSE_ERROR = -32700
    INVALID_REQUEST = -32600
    METHOD_NOT_FOUND = -32601
    INVALID_PARAMS = -32602
    INTERNAL_ERROR = -32603

    SERVER_ERROR_MIN = -32099
    SERVER_ERROR_MAX = -32000

    @classmethod
    def is_server_error(cls, code: int) -> bool:
        return cls.SERVER_ERROR_MIN <= code <= cls.SERVER_ERROR_MAX


class ClientErrorData(BaseModel):
    traceback: str


class ClientError(BaseModel):
    """An error from a client."""

    code: ErrorCode
    message: str
    data: ClientErrorData


class ClientResponse(BaseModel):
    """A response from a client."""

    jsonrpc: Literal["2.0"]
    result: object | None = None
    error: ClientError | None = None
    id: str | int | None

    @model_validator(mode="after")
    def check_result_or_error(self) -> "ClientResponse":
        if (self.result is None) == (self.error is None):
            raise RPCError("Exactly one of 'result' or 'error' must be set.")

        return self


class Client:
    """A client to send messages via a websocket."""

    @override
    def __init__(self, id: str, websocket: WebSocket) -> None:
        super().__init__()
        self._id = id
        self._websocket = websocket
        self._close_event = asyncio.Event()

    @property
    def id(self) -> str:
        """Get the id of the client."""
        return self._id

    async def execute(self, command: Command[T]) -> T:
        """Execute a command on the client.

        :param command: The command to send to the client.
        :raises CommandError: If the client encounters an error.
        :return: The result of the command.
        """
        await self._websocket.send_json(command.to_json())

        response = ClientResponse.model_validate(await self._websocket.receive_json())

        if response.error is not None:
            self._raise(response.error)

        if response.id != command.id:
            raise RPCError(f"Client '{self._id}' returned an invalid response.")

        return cast("T", response.result)

    def _raise(self, error: ClientError) -> NoReturn:
        match error.code:
            case ErrorCode.PARSE_ERROR:
                raise ParseError(error.message)
            case ErrorCode.INVALID_REQUEST:
                raise InvalidRequestError(error.message)
            case ErrorCode.METHOD_NOT_FOUND:
                raise MethodNotFoundError(error.message)
            case ErrorCode.INVALID_PARAMS:
                raise InvalidParamsError(error.message)
            case ErrorCode.INTERNAL_ERROR:
                raise InternalError(error.message)
            case _:
                pass

        if ErrorCode.is_server_error(error.code):
            raise ServerError(error.message)

        raise RPCError(
            f"Error from client '{self._id}':\n{error.message}\n{error.data.traceback}"
        )

    async def close(self) -> None:
        """Close the connection to the client."""
        await self._websocket.close()
        self._close_event.set()

    async def wait_until_closed(self) -> None:
        """Wait until the client connection is closed.

        This method blocks until the close event is triggered,
        indicating that the client has been disconnected.
        """
        await self._close_event.wait()


class ClientHub:
    """A hub for clients."""

    _instance = None
    _lock = asyncio.Lock()
    _clients: ClassVar[dict[str, Client]] = {}

    @override
    def __init__(self) -> None:
        if ClientHub._instance is not None:
            raise RuntimeError("Use get_instance() instead of instantiating directly.")

        super().__init__()
        self.logger = logging.getLogger(__name__)

        self.logger.info("Client Hub initialized.")

    @classmethod
    async def get_instance(cls) -> Self:
        """Get the singleton instance of the class."""
        if cls._instance is not None:
            return cls._instance

        async with cls._lock:
            if cls._instance is None:
                cls._instance = cls()

        return cls._instance

    async def get(self, client_id: str) -> Client:
        """Get a client from the hub.

        :param client_id: The id of the client to get.
        :raises ValueError: If the client is not registered with the hub.
        """
        async with self._lock:
            if client_id not in self._clients:
                raise ValueError(f"Client '{client_id}' is not registered.")

            return self._clients[client_id]

    async def add(self, client_id: str, websocket: WebSocket) -> Client:
        """Add a client to the hub.

        :param client_id: The id of the client to add.
        :param websocket: The websocket of the client.
        :return: The client that was added.
        :raises ValueError: If the client is already registered with the hub.
        """
        async with self._lock:
            if client_id in self._clients:
                raise ValueError(f"Client '{client_id}' is already registered.")

            client = Client(client_id, websocket)
            self._clients[client_id] = client
            self.logger.info("Client '%s' registered.", client_id)

            return client

    async def remove(self, client_id: str, *, close_client: bool = True) -> None:
        """Remove a client from the hub.

        :param client_id: The id of the client to remove.
        :param close_client: Whether to close the client connection.
        :raises ValueError: If the client is not registered with the hub.
        """
        async with self._lock:
            if client_id not in self._clients:
                raise ValueError(f"Client '{client_id}' is not registered.")

            if close_client:
                await self._clients[client_id].close()

            del self._clients[client_id]
            self.logger.info("Client '%s' unregistered.", client_id)


    async def client_ids(self) -> Iterable[str]:
        """Get the ids of all clients registered with the hub.

        :return: The ids of all clients registered with the hub.
        """
        async with self._lock:
            return self._clients.keys()
