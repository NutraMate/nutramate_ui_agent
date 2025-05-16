"""Authentication API."""

from collections.abc import Generator
from http import HTTPStatus
from typing import cast, override

import httpx
import solara
from httpx import Request, Response

from nutramate_ui_agent.api import BASE_URL
from nutramate_ui_agent.api.exceptions import (
    InvalidCredentialsError,
    RefreshTokenExpiredError,
    TokenNotFoundError,
)
from nutramate_ui_agent.scripts.token import access_token, refresh_token
from nutramate_ui_agent.utils import is_testing

URL = BASE_URL / "token"
REFRESH_URL = URL / "refresh"


_username = solara.reactive(value=cast("str | None", None))
_password = solara.reactive(value=cast("str | None", None))


def _is_testing() -> bool:
    """Check if the client is in testing mode.

    :return: True if the client is in testing mode, False otherwise
    """
    return is_testing()


def is_logged_in() -> bool:
    """Check if the client is logged in.

    :return: True if the client is logged in, False otherwise
    """
    return access_token.value is not None and refresh_token.value is not None


def login(*, username: str, password: str) -> None:
    """Login to the API and return the token.

    :param username: Username
    :param password: Password
    :raises InvalidCredentialsError: If the username or password is invalid
    """
    if _is_testing():  # pragma: no cover
        if username == "invalid":
            raise InvalidCredentialsError

        access_token.value = "test-access-token"
        refresh_token.value = "test-refresh-token"
        return

    response = httpx.post(
        str(URL),
        json={"username": username, "password": password},
    )

    if response.status_code == HTTPStatus.UNAUTHORIZED:
        raise InvalidCredentialsError

    response.raise_for_status()

    response_json = response.json()

    access_token.value = response_json["access"]
    refresh_token.value = response_json["refresh"]

    _username.value = username
    _password.value = password


def logout() -> None:
    """Logout and delete the saved token."""
    access_token.value = None
    refresh_token.value = None

    _username.value = None
    _password.value = None


def refresh() -> None:
    """Refresh the access token using the refresh token.
    If the refresh token is expired,
    try logging in again with the previously entered username and password.

    :raises RefreshTokenExpiredError: If the refresh token is expired
    and no username or password is available
    """
    if not is_logged_in():
        raise RuntimeError("Cannot refresh token when the client is not logged in")

    if _is_testing():  # pragma: no cover
        access_token.value = "test-access-token"
        return

    response = httpx.post(
        str(REFRESH_URL),
        json={"refresh": refresh_token.value},
    )

    if response.status_code == HTTPStatus.UNAUTHORIZED:
        if _username.value is None or _password.value is None:
            raise RefreshTokenExpiredError

        try:
            login(username=_username.value, password=_password.value)
        except InvalidCredentialsError as e:
            raise RefreshTokenExpiredError from e

        return

    response.raise_for_status()

    access_token.value = response.json()["access"]


class Auth(httpx.Auth):
    """Authentication for API requests."""

    @override
    def __init__(self) -> None:
        """Initialize the Auth class and load the token from the file system."""
        super().__init__()

    @override
    def auth_flow(self, request: Request) -> Generator[Request, Response]:
        self._set_headers(request)
        response = yield request

        if response.status_code == HTTPStatus.UNAUTHORIZED:
            refresh()

            self._set_headers(request)

            yield request

    def _set_headers(self, request: Request) -> None:
        if access_token.value is None:
            raise TokenNotFoundError

        request.headers["Authorization"] = f"Bearer {access_token.value}"


def get_client() -> httpx.Client:
    """Get an httpx client that is authenticated with the server.

    :return: An authenticated httpx client.
    :raises InvalidCredentialsError: If the client could not be authenticated
    """
    return httpx.Client(auth=Auth())
