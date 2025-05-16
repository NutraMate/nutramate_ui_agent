"""Set an HTTP-only cookie."""

from datetime import datetime
from typing import Literal

import solara

from nutramate_ui_agent.utils.constants import SECRET_KEY
from nutramate_ui_agent.utils.decorators import component

__all__ = [
    "HttpOnlyCookie",
]


@solara.component_vue("httponly_cookie.vue")
def _HttpOnlyCookie(  # noqa: PLR0913
    *,
    key: str,
    value: str | None,
    expires: str | None,
    secure: bool,
    samesite: str | None,
    secret: str,
) -> None:
    pass


@component
def HttpOnlyCookie(
    key: str,
    value: str | None,
    *,
    expires: datetime | None = None,
    secure: bool = False,
    samesite: Literal["lax", "strict", "none"] | None = None,
) -> None:
    """Set an HTTP-only cookie.

    This component is used to set a cookie that is only accessible to the server and
    is not accessible from the javascript on the browser client.

    :param key: The key of the cookie.
    :param value: The value of the cookie or None if the cookie should be deleted.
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
        secret=SECRET_KEY,
    )
