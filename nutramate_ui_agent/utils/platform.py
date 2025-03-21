"""Platform detection."""

import platform
from typing import Final

__all__ = [
    "IS_LINUX",
    "IS_MAC",
    "IS_WINDOWS",
]

IS_LINUX: Final[bool] = platform.system() == "Linux"
IS_MAC: Final[bool] = platform.system() == "Darwin"
IS_WINDOWS: Final[bool] = platform.system() == "Windows"
