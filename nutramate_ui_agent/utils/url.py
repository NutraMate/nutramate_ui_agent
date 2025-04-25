"""URL module."""

from typing import override
from urllib.parse import urljoin

__all__ = ["URL"]


class URL(str):
    """A URL."""

    __slots__ = ("_trailing_slash",)

    def __new__(cls, base: str, *, trailing_slash: bool = False) -> "URL":
        """Create a new URL.

        :param base: The base URL
        :param trailing_slash: Whether the URL should have a trailing slash
        """
        base = base.strip("/")
        if trailing_slash:
            base = base + "/"

        obj = super().__new__(cls, base)
        obj._trailing_slash = trailing_slash
        return obj

    def __truediv__(self, url: str) -> "URL":
        """Join the URL with another string.

        :param other: The other string
        :return: The joined URL
        """
        base = str(self).rstrip("/") + "/"
        url = url.strip("/")

        if self._trailing_slash:
            url = url + "/"

        return URL(urljoin(base, url), trailing_slash=self._trailing_slash)

    @override
    def __repr__(self) -> str:
        return f"URL('{self}')"

    @property
    def value(self) -> str:
        """Get the value of the URL."""
        return str(self)
