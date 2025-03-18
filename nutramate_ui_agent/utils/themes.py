"""Themes of the application."""

from dataclasses import dataclass


@dataclass
class Color:
    """Colors of the application."""

    primary = "#077d76"


@dataclass
class Style:
    """Styles of the application."""

    border = "1px solid grey"
    border_radius = "0.2rem"
    gap = "1rem"


__all__ = ["Color", "Style"]
