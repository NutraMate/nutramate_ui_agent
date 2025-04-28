"""Authentication API."""

import logging
from collections.abc import Generator
from http import HTTPStatus
from typing import override

import httpx
from httpx import Request, Response
from pydantic import BaseModel, PrivateAttr

from nutramate_ui_agent.api import BASE_URL
from nutramate_ui_agent.utils.constants import APP_DIR

URL = BASE_URL / "token/"
REFRESH_URL = URL / "refresh/"

TOKEN_PATH = APP_DIR / "token.json"

logger = logging.getLogger(__name__)


class TokenNotFoundError(Exception):
    """Thrown when the token is not found in the file system."""


class RefreshTokenExpiredError(Exception):
    """Thrown when the refresh token has expired."""


class InvalidCredentialsError(Exception):
    """Thrown when the username or password is invalid."""


class Token(BaseModel):
    """Token model."""

    access: str
    refresh: str

    _username: str | None = PrivateAttr(default=None)
    _password: str | None = PrivateAttr(default=None)

    @staticmethod
    def login(*, username: str, password: str) -> "Token":
        """Login to the API and return the token.

        :param username: Username
        :param password: Password
        :returns: The token
        :raises InvalidCredentialsError: If the username or password is invalid
        """
        response = httpx.post(
            str(URL),
            json={"username": username, "password": password},
        )

        if response.status_code == HTTPStatus.FORBIDDEN:
            raise InvalidCredentialsError

        response.raise_for_status()

        token = Token.model_validate(response.json())
        token._username = username  # noqa: SLF001
        token._password = password  # noqa: SLF001

        token.save()

        return token

    @staticmethod
    def load() -> "Token":
        """Load token from the file system.

        :returns: The loaded token.
        :raises TokenNotFoundError: If the token file is not found
        """
        if not TOKEN_PATH.exists():
            raise TokenNotFoundError

        return Token.model_validate_json(TOKEN_PATH.read_text())

    def save(self) -> None:
        """Save token to the file system."""
        logger.info("Saving token to %s", TOKEN_PATH)
        TOKEN_PATH.write_text(self.model_dump_json(indent=4))

    def refresh_access(self) -> None:
        """Refresh the access token."""
        logger.info("Refreshing access token")

        response = httpx.post(
            str(REFRESH_URL),
            json={"refresh": self.refresh},
        )

        if response.status_code == HTTPStatus.FORBIDDEN:
            raise RefreshTokenExpiredError

        response.raise_for_status()

        self.access = response.json()["access"]


class Auth(httpx.Auth):
    """Authentication for API requests."""

    @override
    def __init__(self, token: str) -> None:
        super().__init__()
        self._token = token

    @override
    def auth_flow(self, request: Request) -> Generator[Request, Response]:
        response = yield request
        if response.status_code == HTTPStatus.UNAUTHORIZED:
            # TODO
            yield request
