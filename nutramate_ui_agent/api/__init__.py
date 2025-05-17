"""API module."""

import logging
from typing import Final

import httpx
from fastapi import status
from httpx import Response
from yarl import URL

from nutramate_ui_agent.api.exceptions import RateLimitError, UnauthorizedError

__all__ = ["BASE_URL", "USE_LLM", "is_available", "raise_for_status"]


BASE_URL = URL("http://34.239.174.192")

USE_LLM: Final[bool] = True

logger = logging.getLogger(__name__)


def is_available(url: URL = BASE_URL) -> bool:
    """Check if the service is available.

    :param url: The URL to check
    :return: True if the service is available, False otherwise
    :raises ValueError: If the given URL is invalid
    """
    from nutramate_ui_agent.api.auth import get_client

    logger.info("Checking availability of %s", url)
    try:
        response = get_client().head(str(url))
    except httpx.TimeoutException:
        return False

    if response.status_code == status.HTTP_401_UNAUTHORIZED:
        raise UnauthorizedError

    if response.status_code != status.HTTP_200_OK:
        raise ValueError(response.status_code)

    return True


def raise_for_status(response: Response) -> None:
    """Check for the status code and raise an exception if necessary.
    :param response: The response to check.
    :raises RateLimitError: If the rate limit is exceeded.
    :raises UnauthorizedError: If the user is not authorized.
    :raises RuntimeError: If the status code is not OK or CREATED.
    """
    if response.status_code == status.HTTP_429_TOO_MANY_REQUESTS:
        raise RateLimitError

    if response.status_code == status.HTTP_401_UNAUTHORIZED:
        raise UnauthorizedError

    if response.status_code not in (status.HTTP_200_OK, status.HTTP_201_CREATED):
        raise RuntimeError(response.text)
