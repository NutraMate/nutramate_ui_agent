"""Themes of the application."""

from dataclasses import dataclass

__all__ = ["Color", "Style"]


@dataclass
class Color:
    """Colors of the application."""

    primary = "#077d76"
    error = "red"


@dataclass
class Style:
    """Styles of the application."""

    border = "1px solid grey"
    border_radius = "0.2rem"
    gap = "1rem"
