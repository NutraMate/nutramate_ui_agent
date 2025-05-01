"""Test the sign in page."""

from unittest.mock import patch

import ipyvuetify as v
import pytest
import solara
from reacton.core import _RenderContext

from nutramate_ui_agent.api.auth import Token
from nutramate_ui_agent.api.exceptions import InvalidCredentialsError
from nutramate_ui_agent.pages.sign_in import Page
from nutramate_ui_agent.utils.alert import alert
from tests.unit.pages import get_patch_target


@pytest.fixture
def rc() -> _RenderContext:
    """Fixture that runs for each test case."""
    return _render()


def _render() -> _RenderContext:
    return solara.render(Page())[1]


def _get_username_text_field(rc: _RenderContext) -> v.TextField:
    return rc.find(v.TextField, meta_ref="username_text_field").widget


def _get_password_text_field(rc: _RenderContext) -> v.TextField:
    return rc.find(v.TextField, meta_ref="password_text_field").widget


def _get_sign_in_button(rc: _RenderContext) -> v.Btn:
    return rc.find(v.Btn, meta_ref="sign_in_button").widget


def test_sign_in_button_disabled_with_empty_fields(rc: _RenderContext) -> None:
    """Test if the sign in button is disabled when
    either username or password is empty.
    """
    username_text_field = _get_username_text_field(rc)
    password_text_field = _get_password_text_field(rc)
    sign_in_button = _get_sign_in_button(rc)

    username_text_field.v_model = ""
    assert sign_in_button.disabled, (
        "Sign in button should be disabled when username is empty"
    )
    password_text_field.v_model = ""
    assert sign_in_button.disabled, (
        "Sign in button should be disabled when password is empty"
    )


def test_sign_in_button_enabled_with_filled_fields(rc: _RenderContext) -> None:
    """Test if the sign in button is enabled when
    both username and password are filled.
    """
    username_text_field = _get_username_text_field(rc)
    password_text_field = _get_password_text_field(rc)
    sign_in_button = _get_sign_in_button(rc)

    username_text_field.v_model = "username"
    password_text_field.v_model = "password"
    assert not sign_in_button.disabled, (
        "Sign in button should be enabled when both username and password are filled"
    )


def test_disable_components_while_signing_in(rc: _RenderContext) -> None:
    """Test if components are disabled while signing in."""
    username_text_field = _get_username_text_field(rc)
    password_text_field = _get_password_text_field(rc)
    sign_in_button = _get_sign_in_button(rc)

    username_text_field.v_model = "username"
    password_text_field.v_model = "password"

    def mock_login(*_: object, **__: object) -> None:
        assert sign_in_button.disabled, (
            "Sign in button should be disabled while signing in"
        )
        assert username_text_field.disabled, (
            "Username text field should be disabled while signing in"
        )
        assert password_text_field.disabled, (
            "Password text field should be disabled while signing in"
        )

    with patch(get_patch_target(Token.login), side_effect=mock_login):
        sign_in_button.click()


def test_invalid_credentials(rc: _RenderContext) -> None:
    """Test if error alert is shown when invalid credentials are provided."""
    sign_in_button = _get_sign_in_button(rc)

    def mock_login(*_: object, **__: object) -> None:
        raise InvalidCredentialsError

    with (
        patch(get_patch_target(Token.login), side_effect=mock_login),
        patch.object(alert, "error") as mock_alert,
    ):
        sign_in_button.click()

        mock_alert.assert_called_once()


def test_unknown_error_when_signing_in(rc: _RenderContext) -> None:
    """Test if an error alert is shown when an unknown error occurs during sign in."""
    sign_in_button = _get_sign_in_button(rc)

    def mock_login(*_: object, **__: object) -> None:
        raise Exception  # noqa: TRY002

    with (
        patch(get_patch_target(Token.login), side_effect=mock_login),
        patch.object(alert, "error") as mock_alert,
    ):
        sign_in_button.click()

        mock_alert.assert_called_once()
