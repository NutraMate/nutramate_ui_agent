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
    RefreshTokenExpiredError,
    TokenNotFoundError,
    UnauthorizedError,
)
from nutramate_ui_agent.utils.constants import ROOT_DIR

URL = BASE_URL / "token"
REFRESH_URL = URL / "refresh"
VERIFY_URL = URL / "verify"

TOKEN_PATH = ROOT_DIR / "token.json"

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

            if TOKEN_PATH.exists():
                cls._instance.load()

        return cls._instance

    @property
    def is_logged_in(self) -> bool:
        """Check if the client is logged in.

        :return: True if the client is logged in, False otherwise
        """
        return self._access is not None and self._refresh is not None

    def login(self, *, username: str, password: str) -> None:
        """Login to the API and return the token.

        :param username: Username
        :param password: Password
        :raises InvalidCredentialsError: If the username or password is invalid
        """
        logger.info("Logging in as '%s'", username)
        response = httpx.post(
            str(URL),
            json={"username": username, "password": password},
        )

        if response.status_code == HTTPStatus.UNAUTHORIZED:
            raise InvalidCredentialsError

        response.raise_for_status()

        response_json = response.json()

        self._access = response_json["access"]
        self._refresh = response_json["refresh"]

        self._username = username
        self._password = password

        self._save()

    def logout(self) -> None:
        """Logout and delete the saved token."""
        logger.info("Logging out")
        self._access = None
        self._refresh = None

        self._username = None
        self._password = None

        TOKEN_PATH.unlink(missing_ok=True)

    def load(self) -> None:
        """Load token from the file system.

        :raises TokenNotFoundError: If the token file is not found
        """
        if not TOKEN_PATH.exists():
            raise TokenNotFoundError

        token_json: dict[str, str] = json.loads(TOKEN_PATH.read_text())

        self._access = token_json["access"]
        self._refresh = token_json["refresh"]

    def _save(self) -> None:
        if not self.is_logged_in:
            raise RuntimeError("Cannot save token when the client is not logged in")

        logger.info("Saving token to %s", TOKEN_PATH)
        TOKEN_PATH.write_text(
            json.dumps({"access": self._access, "refresh": self._refresh})
        )

    def refresh(self) -> None:
        """Refresh the access token using the refresh token.
        If the refresh token is expired,
        try logging in again with the previously entered username and password.

        :raises RefreshTokenExpiredError: If the refresh token is expired
        and no username or password is available
        """
        if not self.is_logged_in:
            raise RuntimeError("Cannot refresh token when the client is not logged in")

        logger.info("Refreshing access token")

        response = httpx.post(
            str(REFRESH_URL),
            json={"refresh": self._refresh},
        )

        if response.status_code == HTTPStatus.UNAUTHORIZED:
            if self._username is None or self._password is None:
                raise RefreshTokenExpiredError

            logger.info("Re-creating tokens using username and password on memory")

            try:
                self.login(username=self._username, password=self._password)
            except InvalidCredentialsError as e:
                raise RefreshTokenExpiredError from e

            return

        response.raise_for_status()

        self._access = response.json()["access"]

        self._save()

    def is_refresh_token_valid(self) -> bool:
        """Check if the refresh token is valid by verifying it with the API.

        :return: True if the refresh token is valid, False otherwise
        :raises RuntimeError: If the verification response is not OK
        """
        logger.info("Verifying refresh token")
        if self._refresh is None:
            return False

        response = httpx.post(
            str(VERIFY_URL),
            json={"token": self._refresh},
        )

        if response.status_code == HTTPStatus.UNAUTHORIZED:
            self.logout()
            return False

        if response.status_code != HTTPStatus.OK:
            raise RuntimeError(response.text)

        return True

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

        :raises TokenNotFoundError: If the token file is not found
        """
        super().__init__()
        self._token = Token()

    @override
    def auth_flow(self, request: Request) -> Generator[Request, Response]:
        self._set_headers(request)
        response = yield request

        if response.status_code == HTTPStatus.UNAUTHORIZED:
            self._token.refresh()

            self._set_headers(request)

            yield request

    def _set_headers(self, request: Request) -> None:
        if not self._token.is_logged_in:
            raise UnauthorizedError

        request.headers["Authorization"] = f"Bearer {self._token!s}"


def get_client() -> httpx.Client:
    """Get an httpx client that is authenticated with the server.

    :return: An authenticated httpx client.
    :raises InvalidCredentialsError: If the client could not be authenticated
    """
    return httpx.Client(auth=Auth())
