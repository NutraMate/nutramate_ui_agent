"""Set HTTP-only cookies for the access and refresh tokens."""

from datetime import UTC, datetime, timedelta
from typing import cast

import solara
import solara.lab

from nutramate_ui_agent.scripts.httponly_cookie import HttpOnlyCookie
from nutramate_ui_agent.utils.decorators import component

access_token = solara.reactive(value=cast("str | None", None))
refresh_token = solara.reactive(value=cast("str | None", None))


@component
def TokenProvider() -> None:
    """Set HTTP-only cookies for the access and refresh tokens.

    This component is used to set the access and refresh tokens as HTTP-only cookies.
    The cookies are set with the `Secure` flag and will expire in 7 days.

    :param access: The access token.
    :param refresh: The refresh token.
    """
    expires = datetime.now(UTC) + timedelta(days=7)

    cookies = solara.lab.cookies.value
    if cookies is not None:
        access_token.value = cookies.get("access_token")
        refresh_token.value = cookies.get("refresh_token")

    HttpOnlyCookie(
        key="access_token",
        value=access_token.value,
        expires=expires,
        secure=True
    )
    HttpOnlyCookie(
        key="refresh_token",
        value=refresh_token.value,
        expires=expires,
        secure=True
    )
