"""Exceptions for the API."""

from typing import override

from requests import Response


class PrescriptionError(Exception):
    """Prescription error."""

    @override
    def __init__(self, msg: str, *, response: Response) -> None:
        super().__init__(msg)
        self.response = response


class RateLimitError(Exception):
    """Rate limit error."""


class KrollError(Exception):
    """Kroll error."""


class EmailError(Exception):
    """Email error."""
