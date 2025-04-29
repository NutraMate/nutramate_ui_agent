"""Auth test cases."""

import json
from unittest.mock import MagicMock, patch

import pytest

from nutramate_ui_agent.api import auth
from nutramate_ui_agent.api.auth import Token
from nutramate_ui_agent.api.exceptions import (
    InvalidCredentialsError,
    RefreshTokenExpiredError,
    TokenNotFoundError,
)
from tests.unit.pages import get_patch_target


class TestToken:
    """Test cases for the Token class."""

    USERNAME = "admin"
    PASSWORD = "pass"
    ACCESS_TOKEN = "access_token"
    REFRESH_TOKEN = "refresh_token"

    def setup_method(self) -> None:
        """Reset the state of the Token class for each test case."""
        Token._instance = None
        Token._access = None
        Token._refresh = None
        Token._username = None
        Token._password = None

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

        with (
            patch(get_patch_target(auth.httpx.post), return_value=mock_response),
            patch.object(Token, "_save") as mock_save,
        ):
            token = Token()
            token.login(username=self.USERNAME, password=self.PASSWORD)

            assert token._access == self.ACCESS_TOKEN
            assert token._refresh == self.REFRESH_TOKEN
            assert token._username == self.USERNAME
            assert token._password == self.PASSWORD
            assert token.is_logged_in

            mock_save.assert_called_once()

    def test_login_invalid_credentials(self) -> None:
        """Test an unsuccessful login.

        This test verifies that the login method correctly raises an
        InvalidCredentialsError when the API returns a 403 response.

        It mocks the HTTP POST request to simulate an invalid login response
        and checks that the InvalidCredentialsError is raised.
        """
        mock_response = MagicMock(status_code=403)

        with patch(get_patch_target(auth.httpx.post), return_value=mock_response):
            token = Token()
            with pytest.raises(InvalidCredentialsError):
                token.login(username=self.USERNAME, password=self.PASSWORD)

    def test_logout(self) -> None:
        """Test the logout functionality.

        This test ensures that the logout method correctly clears the access and
        refresh tokens, as well as the username and password, and deletes the
        token file from the file system.

        It mocks the file system operation to verify that the token file is
        unlinked once, and checks that the Token instance is no longer logged in.
        """
        token = Token()
        token._access = self.ACCESS_TOKEN
        token._refresh = self.REFRESH_TOKEN
        token._username = self.USERNAME
        token._password = self.PASSWORD

        with patch(get_patch_target(auth.TOKEN_PATH.unlink)) as mock_unlink:
            token.logout()

            assert token._access is None
            assert token._refresh is None
            assert token._username is None
            assert token._password is None
            mock_unlink.assert_called_once()

    def test_refresh_raises_when_not_logged_in(self) -> None:
        """Test that the refresh method raises a RuntimeError
        when the client is not logged in.

        This test verifies that the refresh method correctly raises a
        RuntimeError when the client is not logged in.

        It mocks no HTTP requests and checks that the RuntimeError is raised.
        """
        token = Token()

        token._access = None
        token._refresh = None

        with pytest.raises(RuntimeError):
            token.refresh()

    def test_refresh_success(self) -> None:
        """Test a successful token refresh.

        This test verifies that the refresh method correctly updates the access
        token when the API returns a successful response.

        It mocks the HTTP POST request to simulate a successful refresh response
        and checks that the Token instance is correctly populated with the new
        access token and the client is logged in.
        """
        token = Token()
        token._access = self.ACCESS_TOKEN
        token._refresh = self.REFRESH_TOKEN
        token._username = self.USERNAME
        token._password = self.PASSWORD

        new_token = "new_access_token"
        mock_response = MagicMock(status_code=200)
        mock_response.json.return_value = {"access": new_token}

        with (
            patch(get_patch_target(auth.httpx.post), return_value=mock_response),
            patch.object(token, "_save") as mock_save,
        ):
            token.refresh()

        assert token._access == new_token
        mock_save.assert_called_once()

    def test_expired_refresh_token_with_credentials_success(self) -> None:
        """Test a successful token refresh when the refresh token has expired and
        the login credentials are available.

        This test verifies that the refresh method correctly updates the access
        token when the API returns a successful response after retrying the
        refresh request with the login credentials.

        It mocks the HTTP POST request to simulate a forbidden response first
        and then a successful refresh response, and checks that the Token
        instance is correctly populated with the new access token and the
        client is logged in.
        """
        token = Token()
        token._refresh = self.REFRESH_TOKEN
        token._username = self.USERNAME
        token._password = self.PASSWORD

        forbidden_response = MagicMock(status_code=403)
        login_response = MagicMock(status_code=200)
        login_response.json.return_value = {
            "access": self.ACCESS_TOKEN,
            "refresh": self.REFRESH_TOKEN,
        }

        post_side_effect = [forbidden_response, login_response]

        with (
            patch(get_patch_target(auth.httpx.post), side_effect=post_side_effect),
            patch.object(Token, "_save"),
        ):
            token.refresh()

        assert token._access == self.ACCESS_TOKEN

    def test_expired_refresh_token_no_credentials(self) -> None:
        """Test that a RefreshTokenExpiredError is raised when the refresh token has
        expired and there are no login credentials available to login again.

        This test verifies that the refresh method correctly raises a
        RefreshTokenExpiredError when the API returns a 403 response and there are
        no login credentials available to login again.

        It mocks the HTTP POST request to simulate a forbidden response and checks
        that the RefreshTokenExpiredError is raised.
        """
        token = Token()
        token._refresh = self.REFRESH_TOKEN
        token._username = None
        token._password = None

        mock_response = MagicMock(status_code=403)

        with (
            patch(get_patch_target(auth.httpx.post), return_value=mock_response),
            pytest.raises(RefreshTokenExpiredError),
        ):
            token.refresh()

    def test_expired_refresh_invalid_credentials(self) -> None:
        """Test that a RefreshTokenExpiredError is raised when the refresh token has
        expired and the login credentials are invalid.

        This test verifies that the refresh method correctly raises a
        RefreshTokenExpiredError when the API returns a 403 response and the
        login credentials are invalid.

        It mocks the HTTP POST request to simulate a forbidden response and checks
        that the RefreshTokenExpiredError is raised.
        """
        token = Token()
        token._refresh = self.REFRESH_TOKEN
        token._username = "invalid_username"
        token._password = "invalid_password"

        mock_response = MagicMock(status_code=403)

        with (
            patch(get_patch_target(auth.httpx.post), return_value=mock_response),
            pytest.raises(RefreshTokenExpiredError),
        ):
            token.refresh()

    def test_save_when_logged_in(self) -> None:
        """Test that the token is saved correctly when the client is logged in.

        This test verifies that the save method correctly saves the access and
        refresh tokens to the file system when the client is logged in.

        It mocks the file system operation to verify that the token is saved
        correctly and checks that the token is correctly populated.
        """
        token = Token()
        token._access = self.ACCESS_TOKEN
        token._refresh = self.REFRESH_TOKEN

        with patch(get_patch_target(auth.TOKEN_PATH.write_text)) as mock_write:
            token._save()
            mock_write.assert_called_once()
            data = json.loads(mock_write.call_args[0][0])
            assert data["access"] == self.ACCESS_TOKEN
            assert data["refresh"] == self.REFRESH_TOKEN

    def test_save_when_not_logged_in_raises(self) -> None:
        """Test that the save method raises a RuntimeError
        when the client is not logged in.
        """
        token = Token()
        token._access = None
        token._refresh = None

        with pytest.raises(RuntimeError):
            token._save()

    def test_load_success(self) -> None:
        """Test that the load method correctly loads the token from the file system
        when the client is logged in.

        This test verifies that the load method correctly loads the access and
        refresh tokens from the file system when the client is logged in.

        It mocks the file system operation to verify that the token is loaded
        correctly and checks that the token is correctly populated.
        """
        token_data = {"access": self.ACCESS_TOKEN, "refresh": self.REFRESH_TOKEN}

        with (
            patch(get_patch_target(auth.TOKEN_PATH.exists), return_value=True),
            patch(
                get_patch_target(auth.TOKEN_PATH.read_text),
                return_value=json.dumps(token_data),
            ),
        ):
            token = Token()
            token.load()

        assert token._access == self.ACCESS_TOKEN
        assert token._refresh == self.REFRESH_TOKEN

    def test_load_missing_file_raises(self) -> None:
        """Test that the load method raises TokenNotFoundError
        when the token file is missing.

        This test verifies that the load method raises a TokenNotFoundError when
        the token file does not exist in the file system.

        It mocks the file system operation to simulate the absence of the token
        file and checks that the TokenNotFoundError is raised.
        """
        with patch(get_patch_target(auth.TOKEN_PATH.exists), return_value=False):
            token = Token()
            with pytest.raises(TokenNotFoundError):
                token.load()

    def test_str_when_logged_in(self) -> None:
        """Test the __str__ method when the client is logged in.

        This test verifies that the __str__ method returns the access token
        when the client is logged in.
        """
        token = Token()
        token._access = self.ACCESS_TOKEN
        token._refresh = self.REFRESH_TOKEN
        assert str(token) == self.ACCESS_TOKEN

    def test_str_when_not_logged_in_raises(self) -> None:
        """Test the __str__ method when the client is not logged in.

        This test verifies that the __str__ method raises a RuntimeError
        when the client is not logged in.
        """
        token = Token()
        token._access = None
        token._refresh = None
        with pytest.raises(RuntimeError):
            str(token)

    def test_repr(self) -> None:
        """Test the __repr__ method.

        This test verifies that the __repr__ method returns a string representation
        of the Token object, including the access and refresh tokens.
        """
        token = Token()
        token._access = "abc"
        token._refresh = "xyz"
        assert repr(token) == "Token(access=abc, refresh=xyz)"
