"""Interfaces for the application."""

from abc import ABC, abstractmethod
from dataclasses import is_dataclass, replace
from typing import Self, cast

from pydantic import BaseModel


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


class Replaceable:
    """Class that its fields can be replaced."""

    def replace(self, **changes: object) -> Self:
        """Return a new instance replacing specified fields with new values.

        :param changes: The changes to replace
        :return: The replaced instance
        """
        if is_dataclass(self):
            return cast("Self", replace(self, **changes))

        if isinstance(self, BaseModel):
            return cast("Self", self.model_copy(update=changes))

        raise NotImplementedError(
            f"This method is not implemented for class {type(self)}"
        )
