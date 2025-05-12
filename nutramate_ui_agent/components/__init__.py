"""Components for the application."""

# pyright: reportImportCycles=none

import solara

__all__ = [
    "Component",
]

Component = solara.Element[None]


# ruff: noqa: E402

from .error import *
from .head import *
from .inputs import *
from .outputs import *
