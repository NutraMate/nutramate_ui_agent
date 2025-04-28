"""Authentication API."""

import json
import logging
from collections.abc import Generator
from http import HTTPStatus
from typing import Self, cast, override

import httpx
from httpx import Request, Response

from nutramate_ui_agent.api import BASE_URL
from nutramate_ui_agent.api.exceptions import (
    InvalidCredentialsError,
    TokenNotFoundError,
    UnauthorizedError,
)
from nutramate_ui_agent.utils.constants import APP_DIR

URL = BASE_URL / "token/"
REFRESH_URL = URL / "refresh/"

TOKEN_PATH = APP_DIR / "token.json"

logger = logging.getLogger(__name__)


class Token:
    """Token model."""

    _instance: Self | None = None

    _access: str | None = None
    _refresh: str | None = None

    _username: str | None = None
    _password: str | None = None

    @override
    def __new__(cls) -> Self:
        if cls._instance is None:
            cls._instance = super().__new__(cls)

        return cls._instance

    @property
    def is_logged_in(self) -> bool:
        """Check if the client is logged in.

        :return: True if the client is logged in, False otherwise
        """
        return self._access is not None and self._refresh is not None

    @classmethod
    def login(cls, *, username: str, password: str) -> Self:
        """Login to the API and return the token.

        :param username: Username
        :param password: Password
        :returns: The token
        :raises InvalidCredentialsError: If the username or password is invalid
        """
        logger.info("Logging in as %s", username)
        response = httpx.post(
            str(URL),
            json={"username": username, "password": password},
        )

        if response.status_code == HTTPStatus.FORBIDDEN:
            raise InvalidCredentialsError

        response.raise_for_status()

        response_json = response.json()

        cls._access = response_json["access"]
        cls._refresh = response_json["refresh"]

        cls._username = username
        cls._password = password

        cls.save()

        return cls()

    @classmethod
    def logout(cls) -> None:
        """Logout and delete the token file."""
        cls._access = None
        cls._refresh = None

        cls._username = None
        cls._password = None

        TOKEN_PATH.unlink(missing_ok=True)

    @classmethod
    def load(cls) -> Self:
        """Load token from the file system.

        :returns: The loaded token.
        :raises TokenNotFoundError: If the token file is not found
        """
        if not TOKEN_PATH.exists():
            raise TokenNotFoundError

        token_json: dict[str, str] = json.loads(TOKEN_PATH.read_text())

        cls._access = token_json["access"]
        cls._refresh = token_json["refresh"]

        return cls()

    @classmethod
    def save(cls) -> None:
        """Save token to the file system."""
        if not cls.is_logged_in:
            raise RuntimeError("Cannot save token when the client is not logged in")

        logger.info("Saving token to %s", TOKEN_PATH)
        TOKEN_PATH.write_text(
            json.dumps({"access": cls._access, "refresh": cls._refresh})
        )

    @classmethod
    def refresh(cls) -> None:
        """Refresh the access token using the refresh token.
        If the refresh token is expired,
        try logging in again with the username and password.

        :raises InvalidCredentialsError: If the refresh token is expired
        and no username or password is available
        """
        if not cls.is_logged_in:
            raise RuntimeError("Cannot refresh token when the client is not logged in")

        logger.info("Refreshing access token")

        response = httpx.post(
            str(REFRESH_URL),
            json={"refresh": cls._refresh},
        )

        if response.status_code == HTTPStatus.FORBIDDEN:  # refresh token expired
            if cls._username is None or cls._password is None:
                raise InvalidCredentialsError

            cls.login(username=cls._username, password=cls._password)
            return

        response.raise_for_status()

        cls._access = response.json()["access"]

    @override
    def __str__(self) -> str:
        if not self.is_logged_in:
            raise RuntimeError("Cannot cast to str when the client is not logged in")

        return cast("str", self._access)

    @override
    def __repr__(self) -> str:
        return f"Token(access={self._access}, refresh={self._refresh})"


class Auth(httpx.Auth):
    """Authentication for API requests."""

    @override
    def __init__(self) -> None:
        """Initialize the Auth class and load the token from the file system.

        :raises UnauthorizedError: If the token file is not found
        """
        super().__init__()

        try:
            self._token = Token.load()
        except TokenNotFoundError as e:
            raise UnauthorizedError("Could not find the saved token") from e

    @override
    def auth_flow(self, request: Request) -> Generator[Request, Response]:
        self._set_token(request)
        response = yield request

        if response.status_code == HTTPStatus.UNAUTHORIZED:
            self._token.refresh()
            self._token.save()

            self._set_token(request)

            response = yield request

            if response.status_code == HTTPStatus.UNAUTHORIZED:
                raise UnauthorizedError(
                    "The newly created access token was invalid. "
                    "Perhaps the authentication system has changed?"
                )

        yield request

    def _set_token(self, request: Request) -> None:
        request.headers["Authorization"] = f"Bearer {self._token!s}"


def get_client() -> httpx.Client:
    """Get an httpx client that is authenticated with the server.

    :return: An authenticated httpx client.
    :raises InvalidCredentialsError: If the client could not be authenticated
    """
    return httpx.Client(auth=Auth())
