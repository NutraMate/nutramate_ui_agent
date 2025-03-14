"""API module."""

from typing import Final

from furl import furl

BASE_URL = furl("http://34.239.174.192")
BASE_URL_GPT = furl("http://44.200.24.23")

USE_GPT: Final[bool] = True
