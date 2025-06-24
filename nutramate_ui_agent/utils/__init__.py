"""Utils for the application."""

import math
import os

__all__ = [
    "flatten_style",
    "is_pytesting",
    "to_ordinal",
]


def to_ordinal(n: int) -> str:
    """Convert an integer to an ordinal string.

    :param n: The integer to convert
    :return: The ordinal string
    """
    if 11 <= (n % 100) <= 13:  # noqa: PLR2004
        suffix = "th"
    else:
        suffix_map = {1: "st", 2: "nd", 3: "rd"}
        suffix = suffix_map.get(n % 10, "th")

    return f"{n}{suffix}"


def flatten_style(style: dict[str, str] | None) -> str:
    """Flatten a style dictionary to a string.

    :param style: The style dictionary
    :return: The flattened style string
    """
    if style is None:
        return ""

    return "; ".join(f"{k}: {v}" for k, v in style.items())


def get_random_string(length: int) -> str:
    """Get a random string of the given length.

    :param length: The length of the string
    :return: The random string
    """
    return os.urandom(math.ceil(length / 2)).hex()[:length]


def is_pytesting() -> bool:
    """Check if the application is running in a pytest environment.

    :return: True if the application is running in a pytest environment,
    False otherwise
    """
    return "PYTEST_CURRENT_TEST" in os.environ


def is_stress_testing() -> bool:
    """Check if the application is running in a stress testing environment.

    :return: True if the application is running in a stress testing
    environment, False otherwise
    """
    return "STRESS_TEST" in os.environ


def is_encrypting() -> bool:
    """Check if the application is running in encripytion mode.

    :return: True if the application is running in encripytion mode,
    False otherwise
    """
    return "ENCRYPTION" in os.environ
