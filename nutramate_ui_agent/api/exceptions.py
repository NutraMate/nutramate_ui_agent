"""Exceptions for the API."""


class PrescriptionError(Exception):
    """Prescription error."""


class RateLimitError(Exception):
    """Rate limit error."""


class KrollError(Exception):
    """Kroll error."""
