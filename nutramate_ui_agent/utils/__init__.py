"""Utils for the application."""

import logging
import os
from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import is_dataclass, replace
from pathlib import Path
from typing import ParamSpec, Protocol, Self, TypedDict, TypeVar, cast, override

from solara import Generic
from solara.routing import Router

from .alert import *
from .constants import *
from .constants import ERROR_URL
from .themes import *

__all__ = [
    "JsonLike",
    "Replaceable",
    "RequiredMixin",
    "flatten_style",
    "is_testing",
    "to_ordinal",
]


class _TypedDict(TypedDict):
    pass


T = TypeVar("T")
P = ParamSpec("P")
D = TypeVar("D", bound=_TypedDict)


def handle_error(*, router: Router) -> Callable[[Callable[P, T]], Callable[P, T]]:
    """Decorate a function such that unhandled exceptions are caught and
    routed to the error page.

    :param router: Solara router
    :return: Decorated function
    """

    def decorator(func: Callable[P, T]) -> Callable[P, T]:
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            try:
                return func(*args, **kwargs)
            except Exception:
                logger = logging.getLogger(func.__name__)

                logger.exception("Unhandled exception in '%s'", func.__name__)
                router.push(ERROR_URL)

                # Return value will be ignored because of the redirection
                return cast("T", None)

        return wrapper

    return decorator


class RequiredMixin(ABC):
    """Mixin to check required fields in dataclasses."""

    @abstractmethod
    def required_fields(self) -> list[str]:
        """Get the list of required fields."""

    def are_required_filled(self) -> bool:
        """Check if all required fields are filled.

        :return: True if all required fields are filled, False otherwise
        """
        return all(getattr(self, field) for field in self.required_fields())

    def get_missing_fields(self) -> list[str]:
        """Get the list of unfilled required fields.

        :return: List of unfilled required fields
        """
        return [field for field in self.required_fields() if not getattr(self, field)]


class JsonLike(Generic[T, D], Protocol):
    """Protocol for json-like objects."""

    @staticmethod
    def from_json(json: D | None, **kwargs: object) -> T:
        """Create an object from a json-like dictionary.

        :param json: The json-like dictionary or None to create a default object
        :param kwargs: Additional keyword arguments to pass to the constructor
        :return: The object created from the json-like dictionary
        """

    def to_json(self) -> D:
        """Convert this data to a json-like dictionary.

        :return: A dictionary representation of this data
        """


def to_ordinal(n: int) -> str:
    """Convert an integer to an ordinal string.

    :param n: The integer to convert
    :return: The ordinal string
    """
    if 11 <= (n % 100) <= 13:  # noqa: PLR2004
        suffix = "th"
    else:
        suffix_map = {1: "st", 2: "nd", 3: "rd"}
        suffix = suffix_map.get(n % 10, "th")

    return f"{n}{suffix}"


class Replaceable:
    """Class that its fields can be replaced."""

    def replace(self, **changes: object) -> Self:
        """Return a new instance replacing specified fields with new values.

        :param changes: The changes to replace
        :return: The replaced instance
        """
        if not is_dataclass(self):
            raise NotImplementedError(
                f"This method is not implemented for class {type(self)}"
            )

        return cast("Self", replace(self, **changes))


class File(Replaceable):
    """A file."""

    @override
    def __init__(
        self,
        *,
        name: str = "",
        size: int = 0,
        type_: str = "",
        data: bytes | Path = b"",
    ) -> None:
        """Create a file.

        :param name: Name of the file
        :param size: Size of the file in bytes
        :param type_: Type of the file, e.g. "image/png"
        :param data: Binary data of the file or Path to the file
        """
        self._name = name
        self._size = size
        self._type = type_
        self._data = data

    @property
    def name(self) -> str:
        """Get the name of the file."""
        return self._name

    @property
    def size(self) -> int:
        """Get the size of the file."""
        return self._size

    @property
    def type(self) -> str:
        """Get the type of the file."""
        return self._type

    @property
    def data(self) -> bytes:
        """Get the data of the file."""
        return self._data if isinstance(self._data, bytes) else self._data.read_bytes()

    @override
    def replace(self, **changes: object) -> Self:
        name = changes.get("name", self._name)
        size = changes.get("size", self._size)
        type_ = changes.get("type", self._type)
        data = changes.get("data", self._data)

        if not isinstance(name, str):
            raise TypeError(f"name must be a string, got {type(name)}")

        if not isinstance(size, int):
            raise TypeError(f"size must be an int, got {type(size)}")

        if not isinstance(type_, str):
            raise TypeError(f"type_ must be a string, got {type(type_)}")

        if not isinstance(data, (bytes, Path)):
            raise TypeError(f"data must be bytes or Path, got {type(data)}")

        return type(self)(name=name, size=size, type_=type_, data=data)

    @override
    def __str__(self) -> str:
        return (
            f"{self.__class__.__name__}(name='{self._name}', size={self._size}, "
            f"type='{self._type}')"
        )

    @override
    def __repr__(self) -> str:
        return str(self)

    @override
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, File):
            return False

        return (
            self._name == other._name
            and self._size == other._size
            and self._type == other._type
            and self._data == other._data
        )

    @override
    def __hash__(self) -> int:
        return hash((self._name, self._size, self._type, self._data))


def flatten_style(style: dict[str, str] | None) -> str:
    """Flatten a style dictionary to a string.

    :param style: The style dictionary
    :return: The flattened style string
    """
    if style is None:
        return ""

    return "; ".join(f"{k}: {v}" for k, v in style.items())


def is_testing() -> bool:
    """Check if the application is running in a testing environment.

    :return: True if the application is running in a testing environment,
    False otherwise
    """
    return "PYTEST_CURRENT_TEST" in os.environ
