"""Remote Procedure Call API."""

import asyncio
import contextlib
import logging
import time
from collections.abc import Iterable
from datetime import timedelta
from enum import IntEnum
from typing import (
    ClassVar,
    Literal,
    NoReturn,
    Self,
    TypedDict,
    TypeVar,
    cast,
    override,
)

from fastapi import WebSocket, WebSocketDisconnect
from pydantic import BaseModel, model_validator

from nutramate_ui_agent.api.rpc.command import Command
from nutramate_ui_agent.api.rpc.exceptions import (
    DisconnectedError,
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


class Notification(TypedDict):
    jsonrpc: Literal["2.0"]
    method: str
    params: dict[str, object]


class ClientError(BaseModel):
    """An error from a client."""

    code: ErrorCode
    message: str
    data: object | None = None


class ClientResponse(BaseModel):
    """A response from a client."""

    jsonrpc: Literal["2.0"]
    result: object | None = None
    error: ClientError | None = None
    id: str | int | None

    @model_validator(mode="before")
    @classmethod
    def check_result_or_error(cls, values: dict[str, object]) -> dict[str, object]:
        """Check that exactly one of 'result' or 'error' is set."""
        has_result = "result" in values
        has_error = "error" in values

        if has_result == has_error:
            raise RPCError("Exactly one of 'result' or 'error' must be present.")

        return values


class Client:
    """A client to send messages via a websocket."""

    @override
    def __init__(self, id: str, websocket: WebSocket) -> None:
        super().__init__()
        self._id = id
        self._websocket = websocket
        self._close_event = asyncio.Event()
        self._logger = logging.getLogger(__name__)

        self._prev_response_id: str | int | None = "_init"
        self._messages = asyncio.Queue[ClientResponse]()

        asyncio.create_task(self._receive())  # noqa: RUF006

    @property
    def id(self) -> str:
        """Get the id of the client."""
        return self._id

    async def _receive(self) -> None:
        while not self._close_event.is_set():
            try:
                json_data = await self._websocket.receive_json()
            except WebSocketDisconnect as e:
                await self.close()

                raise DisconnectedError(f"Client '{self._id}' disconnected.") from e

            response = ClientResponse.model_validate(json_data)
            if response.id == self._prev_response_id:
                self._logger.warning(
                    "Duplicated response from client '%s': %s", self._id, response
                )
                continue

            self._prev_response_id = response.id
            await self._messages.put(response)

    async def execute(self, command: Command[T]) -> T:
        """Execute a command on the client.

        :param command: The command to execute on the client.
        :return: The result of the command.
        :raises DisconnectedError: If the client is disconnected.
        :raises RPCError: If the client returns an invalid response.
        """
        command_json = command.to_json()
        self._logger.info("Sending command to client '%s': %s", self._id, command_json)

        try:
            await self._websocket.send_json(command_json)
        except (RuntimeError, WebSocketDisconnect) as e:
            await self.close()

            raise DisconnectedError(f"Client '{self._id}' disconnected.") from e

        start = time.time()
        response = await self._messages.get()
        self._logger.info(
            "Received response from client '%s' after %.2f seconds: %s",
            self._id,
            time.time() - start,
            response,
        )

        if response.error is not None:
            self._raise(response.error)

        if response.id != command.id:
            raise RPCError(
                f"Client '{self._id}' returned a response with the wrong id."
            )

        return cast("T", response.result)

    async def notify(self, notification: Notification) -> None:
        """Send a notification to the client.
        :param notification: The notification to send to the client.
        :raises DisconnectedError: If the client is disconnected.
        """
        try:
            await self._websocket.send_json(notification)
        except (RuntimeError, WebSocketDisconnect) as e:
            raise DisconnectedError(f"Client '{self._id}' disconnected.") from e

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
            f"Error from client '{self._id}':\n{error.message}\n{error.data}"
        )

    async def close(self) -> None:
        """Close the connection to the client and remove it from the hub."""
        await self._websocket.close()
        self._close_event.set()

        hub = await ClientHub.get_instance()

        with contextlib.suppress(ValueError):
            await hub.remove(self._id)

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

        asyncio.get_running_loop().create_task(self._send_ping())

        self.logger.info("Client Hub initialized.")

    async def _send_ping(self) -> None:
        interval = timedelta(minutes=5)

        ping: Notification = {
            "jsonrpc": "2.0",
            "method": "ping",
            "params": {},
        }

        while True:
            await asyncio.sleep(interval.total_seconds())

            self.logger.info("Sending ping to %d clients...", len(self._clients))

            async with self._lock:
                for client in list(self._clients.values()):
                    try:
                        await client.notify(ping)
                    except DisconnectedError:
                        await client.close()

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

    async def remove(self, client_id: str) -> None:
        """Remove a client from the hub.

        :param client_id: The id of the client to remove.
        :raises ValueError: If the client is not registered with the hub.
        """
        async with self._lock:
            if client_id not in self._clients:
                raise ValueError(f"Client '{client_id}' is not registered.")

            del self._clients[client_id]
            self.logger.info("Client '%s' unregistered.", client_id)

    async def client_ids(self) -> Iterable[str]:
        """Get the ids of all clients registered with the hub.

        :return: The ids of all clients registered with the hub.
        """
        async with self._lock:
            return self._clients.keys()
