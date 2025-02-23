"""Exceptions for the API."""


class PrescriptionError(Exception):
    """Prescription error."""


class RateLimitError(PrescriptionError):
    """Rate limit error."""


class KrollError(Exception):
    """Kroll error."""


class EmailError(Exception):
    """Email error."""
