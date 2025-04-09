"""API module."""

from http import HTTPStatus
from typing import Final

import requests
from furl import furl

from nutramate_ui_agent.api.exceptions import RateLimitError, UnauthorizedError

BASE_URL = furl("http://34.239.174.192")
BASE_URL_GPT = furl("http://44.200.24.23")

USE_GPT: Final[bool] = True


def is_available(url: furl = BASE_URL) -> bool:
    """Check if the service is available.

    :return: True if the service is available, False otherwise
    """
    try:
        response = requests.get(url, timeout=5)
    except requests.exceptions.Timeout:
        return False

    return response.status_code == HTTPStatus.OK


def raise_for_status(response: requests.Response) -> None:
    """Check for the status code and raise an exception if necessary.
    :param response: The response to check.
    :raises RateLimitError: If the rate limit is exceeded.
    :raises RuntimeError: If the status code is not OK or CREATED.
    """
    if response.status_code == HTTPStatus.TOO_MANY_REQUESTS:
        raise RateLimitError("Rate limit exceeded.")

    if response.status_code == HTTPStatus.UNAUTHORIZED:
        raise UnauthorizedError("Unauthorized.")

    if response.status_code not in (HTTPStatus.OK, HTTPStatus.CREATED):
        raise RuntimeError(response.text)
