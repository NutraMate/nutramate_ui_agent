"""Set an HTTP-only cookie."""

from datetime import UTC, datetime, timedelta
from typing import Literal

import solara

from nutramate_ui_agent.utils.constants import SECRET_KEY
from nutramate_ui_agent.utils.decorators import component


@solara.component_vue("httponly_cookie.vue")
def _HttpOnlyCookie(  # noqa: PLR0913
    *,
    key: str,
    value: str,
    expires: str | None,
    secure: bool,
    samesite: str | None,
    secret: str
) -> None:
    pass


@component
def HttpOnlyCookie(
    key: str,
    value: str,
    *,
    expires: datetime | None = None,
    secure: bool = False,
    samesite: Literal["lax", "strict", "none"] | None = None
) -> None:
    """Set an HTTP-only cookie.

    This component is used to set a cookie that is only accessible to the server and
    is not accessible from the javascript on the browser client.

    :param key: The key of the cookie.
    :param value: The value of the cookie.
    :param expires: The date and time when the cookie should expire. If `None`, the
        cookie will not expire.
    :param secure: If `True`, the cookie will be set with the `Secure` flag.
    :param samesite: If `True`, the cookie will be set with the `SameSite` flag.
    """
    _HttpOnlyCookie(
        key=key,
        value=value,
        expires=None if expires is None else expires.isoformat(),
        secure=secure,
        samesite=samesite,
        secret=SECRET_KEY
    )


@component
def TokenCookie(access: str, refresh: str) -> None:
    """Set HTTP-only cookies for the access and refresh tokens.

    This component is used to set the access and refresh tokens as HTTP-only cookies.
    The cookies are set with the `Secure` flag and will expire in 7 days.

    :param access: The access token.
    :param refresh: The refresh token.
    """
    expires = datetime.now(UTC) + timedelta(days=7)

    HttpOnlyCookie(key="access", value=access, expires=expires, secure=True)
    HttpOnlyCookie(key="refresh", value=refresh, expires=expires, secure=True)
