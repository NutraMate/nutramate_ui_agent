"""Exceptions for the API."""


class PrescriptionError(Exception):
    """Prescription error."""


class RateLimitError(Exception):
    """Rate limit error."""


class KrollError(Exception):
    """Kroll error."""


class UnauthorizedError(Exception):
    """Exception raised when the user is not authenticated."""


class TokenNotFoundError(UnauthorizedError):
    """Thrown when the token is not found in the file system."""


class RefreshTokenExpiredError(UnauthorizedError):
    """Thrown when the refresh token has expired."""


class InvalidCredentialsError(UnauthorizedError):
    """Thrown when the username or password is invalid."""


class CommandError(Exception):
    """Command error."""
