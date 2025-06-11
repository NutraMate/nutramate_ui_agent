"""A file."""

from pathlib import Path
from typing import Self, override

from pydantic import BaseModel, PrivateAttr

from nutramate_ui_agent.api.crypto import decrypt, read_bytes
from nutramate_ui_agent.utils.interfaces import Replaceable

__all__ = ["File"]


class File(BaseModel, Replaceable):
    """A file."""

    name: str = ""
    size: int = 0
    type_: str = ""
    _data: bytes | Path = PrivateAttr(b"")

    model_config = {
        "frozen": True,
    }

    @override
    def __init__(
        self, name: str = "", size: int = 0, type_: str = "", data: bytes | Path = b""
    ) -> None:
        super().__init__(name=name, size=size, type_=type_)
        self._data = data

    @property
    def data(self) -> bytes:
        """Get the data of the file."""
        if isinstance(self._data, bytes):
            return self._data

        self._data = read_bytes(self._data)
        return self._data

    @override
    def replace(self, **changes: object) -> Self:
        name = changes.get("name", self.name)
        size = changes.get("size", self.size)
        type_ = changes.get("type", self.type_)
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
            f"{self.__class__.__name__}(name='{self.name}', size={self.size}, "
            f"type='{self.type_}')"
        )

    @override
    def __repr__(self) -> str:
        return str(self)

    @override
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, File):
            return False

        return (
            self.name == other.name
            and self.size == other.size
            and self.type_ == other.type_
            and self._data == other._data
        )

    @override
    def __hash__(self) -> int:
        return hash((self.name, self.size, self.type_, self._data))
