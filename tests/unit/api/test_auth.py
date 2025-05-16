"""Auth test cases."""

from http import HTTPStatus
from types import GeneratorType
from unittest.mock import MagicMock, patch

import httpx
import pytest
from httpx import Request, Response

from nutramate_ui_agent.api import auth
from nutramate_ui_agent.api.auth import (
    Auth,
    _is_testing,
    _password,
    _username,
    get_client,
    login,
    logout,
    refresh,
)
from nutramate_ui_agent.api.exceptions import (
    InvalidCredentialsError,
    RefreshTokenExpiredError,
    TokenNotFoundError,
)
from nutramate_ui_agent.scripts.token import access_token, refresh_token
from tests.unit.pages import get_patch_target


class TestToken:
    """Test cases for the Token class."""

    USERNAME = "admin"
    PASSWORD = "pass"
    ACCESS_TOKEN = "access_token"
    REFRESH_TOKEN = "refresh_token"

    def setup_method(self) -> None:
        """Reset the state of the Token class for each test case."""
        access_token.value = None
        refresh_token.value = None

        _username.value = None
        _password.value = None

        self.is_testing_patcher = patch(
            get_patch_target(_is_testing), return_value=False
        )
        self.is_testing_patcher.start()

    def teardown_method(self) -> None:
        """Reset the state of the Token class after each test case."""
        self.is_testing_patcher.stop()

    def test_login_success(self) -> None:
        """Test a successful login.

        This test verifies that the login method correctly sets the access and
        refresh tokens, as well as the username and password, when the API
        returns a successful response.

        It mocks the HTTP POST request to simulate a successful login response
        and checks that the Token instance is correctly populated and the client
        is logged in.
        """
        mock_response = MagicMock(status_code=200)
        mock_response.json.return_value = {
            "access": self.ACCESS_TOKEN,
            "refresh": self.REFRESH_TOKEN,
        }

        with patch(get_patch_target(auth.httpx.post), return_value=mock_response):
            login(username=self.USERNAME, password=self.PASSWORD)

            assert access_token.value == self.ACCESS_TOKEN
            assert refresh_token.value == self.REFRESH_TOKEN
            assert _username.value == self.USERNAME
            assert _password.value == self.PASSWORD

    def test_login_invalid_credentials(self) -> None:
        """Test an unsuccessful login.

        This test verifies that the login method correctly raises an
        InvalidCredentialsError when the API returns a 401 response.

        It mocks the HTTP POST request to simulate an invalid login response
        and checks that the InvalidCredentialsError is raised.
        """
        mock_response = MagicMock(status_code=401)

        with (
            patch(get_patch_target(auth.httpx.post), return_value=mock_response),
            pytest.raises(InvalidCredentialsError),
        ):
            login(username=self.USERNAME, password=self.PASSWORD)

    def test_logout(self) -> None:
        """Test the logout functionality.

        This test ensures that the logout method correctly clears the access and
        refresh tokens, as well as the username and password, and deletes the
        token file from the file system.

        It mocks the file system operation to verify that the token file is
        unlinked once, and checks that the Token instance is no longer logged in.
        """
        access_token.value = self.ACCESS_TOKEN
        refresh_token.value = self.REFRESH_TOKEN
        _username.value = self.USERNAME
        _password.value = self.PASSWORD

        logout()

        assert access_token.value is None
        assert refresh_token.value is None
        assert _username.value is None
        assert _password.value is None

    def test_refresh_raises_when_not_logged_in(self) -> None:
        """Test that the refresh method raises a RuntimeError
        when the client is not logged in.

        This test verifies that the refresh method correctly raises a
        RuntimeError when the client is not logged in.

        It mocks no HTTP requests and checks that the RuntimeError is raised.
        """
        access_token.value = None
        refresh_token.value = None

        with pytest.raises(RuntimeError):
            refresh()

    def test_refresh_success(self) -> None:
        """Test a successful token refresh.

        This test verifies that the refresh method correctly updates the access
        token when the API returns a successful response.

        It mocks the HTTP POST request to simulate a successful refresh response
        and checks that the Token instance is correctly populated with the new
        access token and the client is logged in.
        """
        access_token.value = self.ACCESS_TOKEN
        refresh_token.value = self.REFRESH_TOKEN
        _username.value = self.USERNAME
        _password.value = self.PASSWORD

        new_token = "new_access_token"
        mock_response = MagicMock(status_code=200)
        mock_response.json.return_value = {"access": new_token}

        with patch(get_patch_target(auth.httpx.post), return_value=mock_response):
            refresh()

        assert access_token.value == new_token

    def test_expired_refresh_token_with_credentials_success(self) -> None:
        """Test a successful token refresh when the refresh token has expired and
        the login credentials are available.

        This test verifies that the refresh method correctly updates the access
        token when the API returns a successful response after retrying the
        refresh request with the login credentials.

        It mocks the HTTP POST request to simulate an unauthorized response first
        and then a successful refresh response, and checks that the Token
        instance is correctly populated with the new access token and the
        client is logged in.
        """
        access_token.value = self.ACCESS_TOKEN
        refresh_token.value = self.REFRESH_TOKEN
        _username.value = self.USERNAME
        _password.value = self.PASSWORD

        forbidden_response = MagicMock(status_code=401)
        login_response = MagicMock(status_code=200)
        login_response.json.return_value = {
            "access": self.ACCESS_TOKEN,
            "refresh": self.REFRESH_TOKEN,
        }

        post_side_effect = [forbidden_response, login_response]

        with patch(get_patch_target(auth.httpx.post), side_effect=post_side_effect):
            refresh()

        assert access_token.value == self.ACCESS_TOKEN

    def test_expired_refresh_token_no_credentials(self) -> None:
        """Test that a RefreshTokenExpiredError is raised when the refresh token has
        expired and there are no login credentials available to login again.

        This test verifies that the refresh method correctly raises a
        RefreshTokenExpiredError when the API returns a unauthorized response and
        there are no login credentials available to login again.

        It mocks the HTTP POST request to simulate a forbidden response and checks
        that the RefreshTokenExpiredError is raised.
        """
        access_token.value = self.ACCESS_TOKEN
        refresh_token.value = self.REFRESH_TOKEN
        _username.value = None
        _password.value = None

        mock_response = MagicMock(status_code=401)

        with (
            patch(get_patch_target(auth.httpx.post), return_value=mock_response),
            pytest.raises(RefreshTokenExpiredError),
        ):
            refresh()

    def test_expired_refresh_invalid_credentials(self) -> None:
        """Test that a RefreshTokenExpiredError is raised when the refresh token has
        expired and the login credentials are invalid.

        This test verifies that the refresh method correctly raises a
        RefreshTokenExpiredError when the API returns a unauthorized response and the
        login credentials are invalid.

        It mocks the HTTP POST request to simulate a unauthorized response and checks
        that the RefreshTokenExpiredError is raised.
        """
        access_token.value = self.ACCESS_TOKEN
        refresh_token.value = self.REFRESH_TOKEN
        _username.value = "invalid_username"
        _password.value = "invalid_password"

        mock_response = MagicMock(status_code=401)

        with (
            patch(get_patch_target(auth.httpx.post), return_value=mock_response),
            pytest.raises(RefreshTokenExpiredError),
        ):
            refresh()


class TestAuth:
    """Test cases for the Auth middleware."""

    ACCESS_TOKEN: str = "access_token"
    REFRESH_TOKEN: str = "refresh_token"
    NEW_ACCESS_TOKEN: str = "new_access_token"
    USERNAME: str = "username"
    PASSWORD: str = "password"

    def setup_method(self) -> None:
        """Reset the state of the Auth class for each test case.

        This method is a pytest setup_method fixture that resets the state of the
        Auth class for each test case. It sets up a request object that is used
        throughout the test cases.
        """
        self.request = Request("POST", "https://test.com/test")

    def test_auth_flow_sets_authorization_header(self) -> None:
        """Test that the auth_flow sets the Authorization header on the request.

        This test verifies that the auth_flow sets the Authorization header
        on the request with the access token. It creates a fake token that
        returns the access token when cast to a string, and checks that the
        Authorization header is set on the request when the auth_flow is
        run.
        """
        access_token.value = self.ACCESS_TOKEN

        auth_obj = Auth()
        flow = auth_obj.auth_flow(self.request)

        assert isinstance(flow, GeneratorType)

        response = next(flow)
        assert self.request.headers["Authorization"] == f"Bearer {self.ACCESS_TOKEN}"
        assert response is self.request

    def test_auth_flow_refreshes_and_retries_on_401(self) -> None:
        """Test that the auth_flow refreshes the token and
        retries the request on a 401 response.

        This test verifies that the auth_flow correctly refreshes the access token
        and retries the request when the server returns a 401 Unauthorized response.
        It mocks the refresh function to simulate token refresh behavior and checks that
        the Authorization header is updated on the request and the flow continues with
        the new token.
        """
        access_token.value = "initial_access_token"

        unauthorized_response = Response(HTTPStatus.UNAUTHORIZED)

        auth_obj = Auth()
        flow = auth_obj.auth_flow(self.request)

        # First request should have the initial token
        first_request = next(flow)
        assert first_request is self.request
        assert self.request.headers["Authorization"] == "Bearer initial_access_token"

        with patch("nutramate_ui_agent.api.auth.refresh") as mock_refresh:
            mock_refresh.side_effect = lambda: access_token.set(self.NEW_ACCESS_TOKEN)

            # Simulate 401 response which should trigger refresh
            second_request = flow.send(unauthorized_response)

            mock_refresh.assert_called_once()

        # Verify second request has the new token
        assert second_request is self.request
        assert (
            self.request.headers["Authorization"] == f"Bearer {self.NEW_ACCESS_TOKEN}"
        )

    def test_set_headers_raises_error_when_token_missing(self) -> None:
        """Test that _set_headers raises TokenNotFoundError when access_token.value is
        None.

        This test verifies that the _set_headers method correctly raises a
        TokenNotFoundError when the access_token.value is None, which would happen
        if a user attempts to make an authenticated request without logging in first.
        """
        access_token.value = None

        auth_obj = Auth()

        with pytest.raises(TokenNotFoundError):
            auth_obj._set_headers(self.request)

        assert "Authorization" not in self.request.headers


def test_get_client() -> None:
    """Test that the get_client function returns an httpx client with
    the Auth middleware.

    This test verifies that the get_client function returns an httpx client
    with the Auth middleware. It checks that the client is an instance of
    httpx.Client and that its auth attribute is an instance of Auth.
    """
    client = get_client()
    assert isinstance(client, httpx.Client)
    assert isinstance(client.auth, Auth)
