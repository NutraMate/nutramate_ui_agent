"""Utils for the application."""

import os
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Protocol

from .alert import *  # noqa: F403

APP_DIR = Path(__file__).parent.parent
ROOT_DIR = APP_DIR.parent
LOGS_DIR = ROOT_DIR / "logs"
STORAGE_DIR = ROOT_DIR / "storage"

IS_PRODUCTION = bool(os.getenv("PRODUCTION"))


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


class DictLike(Protocol):
    """Protocol for dict-like objects."""

    def to_dict(self) -> dict[str, Any]:
        """Convert this data to a dictionary.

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
