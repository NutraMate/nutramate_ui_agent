"""Platform detection."""

import platform
import sys
from enum import Enum
from typing import override

__all__ = [
    "OSNotSupportedError",
    "OperatingSystem",
    "get_operating_system",
]

WINDOWS_11_BUILD_NUMBER = 22000


class OSNotSupportedError(Exception):
    """Exception raised when the OS is not supported."""


class WindowsVersion(Enum):
    XP = 2600
    SEVEN = 7600
    EIGHT = 9200
    TEN = 10240
    ELEVEN = 22000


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


def get_operating_system() -> OperatingSystem:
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


def get_windows_version() -> WindowsVersion:
    """Get the current Windows version as an enum.

    :return: The current Windows version
    :raises OSNotSupportedError: If the operating system is not Windows
    """
    if get_operating_system() != OperatingSystem.WINDOWS:
        raise OSNotSupportedError("Not running on Windows")

    build = sys.getwindowsversion().build

    if build >= WindowsVersion.ELEVEN.value:
        return WindowsVersion.ELEVEN
    if build >= WindowsVersion.TEN.value:
        return WindowsVersion.TEN
    if build >= WindowsVersion.EIGHT.value:
        return WindowsVersion.EIGHT
    if build >= WindowsVersion.SEVEN.value:
        return WindowsVersion.SEVEN

    return WindowsVersion.XP
