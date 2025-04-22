"""URL module."""

from typing import override
from urllib.parse import urljoin

__all__ = ["URL"]


class URL(str):
    """A URL."""

    __slots__ = ()

    @override
    def __new__(cls, base: str) -> "URL":
        return str.__new__(cls, base.rstrip("/") + "/")

    def __truediv__(self, other: str) -> "URL":
        """Join the URL with another string.

        :param other: The other string
        :return: The joined URL
        """
        return URL(urljoin(str(self), other + "/"))

    @override
    def __repr__(self) -> str:
        return f"URL('{self}')"

    @property
    def value(self) -> str:
        """Get the value of the URL."""
        return str(self)
