"""Platform detection."""

import platform
from enum import Enum
from typing import override

__all__ = [
    "OSNotSupportedError",
    "OperatingSystem",
    "get",
]


class OSNotSupportedError(Exception):
    """Exception raised when the OS is not supported."""


class OperatingSystem(Enum):
    """Operating system."""

    WINDOWS = "Windows"
    MAC = "Mac"
    LINUX = "Linux"
    JAVA = "Java"
    FREEBSD = "FreeBSD"
    OPENBSD = "OpenBSD"
    NETBSD = "NetBSD"

    @override
    def __str__(self) -> str:
        return self.value


def get() -> OperatingSystem:
    """Get the current operating system.

    :return: The current operating system
    :raises RuntimeError: If the operating system is not recognized.
    """
    system = platform.system()
    match system:
        case "Windows":
            os = OperatingSystem.WINDOWS
        case "Darwin":
            os = OperatingSystem.MAC
        case "Linux":
            os = OperatingSystem.LINUX
        case "Java":
            os = OperatingSystem.JAVA
        case "FreeBSD":
            os = OperatingSystem.FREEBSD
        case "OpenBSD":
            os = OperatingSystem.OPENBSD
        case "NetBSD":
            os = OperatingSystem.NETBSD
        case _:
            raise RuntimeError(f"Unrecognized operating system: {system}")

    return os
