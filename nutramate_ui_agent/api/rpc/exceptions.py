"""Exceptions for the RPC."""

__all__ = [
    "DisconnectedError",
    "InternalError",
    "InvalidParamsError",
    "InvalidRequestError",
    "MethodNotFoundError",
    "ParseError",
    "RPCError",
    "ServerError",
]


class RPCError(Exception):
    """RPC error."""


class DisconnectedError(RPCError):
    """The client is disconnected."""


class ParseError(RPCError):
    """Invalid JSON was received by the server.
    An error occurred on the server while parsing the JSON text.
    """


class InvalidRequestError(RPCError):
    """The JSON sent is not a valid Request object."""


class MethodNotFoundError(RPCError):
    """The method does not exist / is not available."""


class InvalidParamsError(RPCError):
    """Invalid method parameter(s)."""


class InternalError(RPCError):
    """Internal JSON-RPC error."""


class ServerError(RPCError):
    """Server error."""
