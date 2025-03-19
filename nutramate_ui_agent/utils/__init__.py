"""Utils for the application."""

from abc import ABC, abstractmethod
from dataclasses import replace
from typing import Any, Protocol, Self

from .alert import *
from .constants import *
from .themes import *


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


class JsonLike(Protocol):
    """Protocol for json-like objects."""

    @staticmethod
    def from_json(json: dict[str, Any], **kwargs: dict[str:Any]) -> "JsonLike":
        """Create an object from a json-like dictionary.

        :param json: The json-like dictionary
        :param kwargs: Additional keyword arguments to pass to the constructor
        :return: The object created from the json-like dictionary
        """

    def to_json(self) -> dict[str, Any]:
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

    def replace(self, **changes: dict[str, Any]) -> Self:
        """Return a new instance replacing specified fields with new values.

        :param changes: The changes to replace
        :return: The replaced instance
        """
        return replace(self, **changes)


def flatten_style(style: dict[str, str] | None) -> str:
    """Flatten a style dictionary to a string.

    :param style: The style dictionary
    :return: The flattened style string
    """
    if style is None:
        return ""

    return "; ".join(f"{k}: {v}" for k, v in style.items())


__all__ = [
    "JsonLike",
    "Replaceable",
    "RequiredMixin",
    "flatten_style",
    "to_ordinal",
]
