"""Constants for the application."""

import os
from pathlib import Path
from typing import Final

__all__ = [
    "APP_DIR",
    "ERROR_URL",
    "IMAGES_DIR",
    "IS_PRODUCTION",
    "LOGS_DIR",
    "NOT_FOUND_URL",
    "PUBLIC_DIR",
    "ROOT_DIR",
    "SIGN_IN_URL",
]

APP_DIR: Final[Path] = Path(__file__).parent.parent
ROOT_DIR: Final[Path] = APP_DIR.parent
LOGS_DIR: Final[Path] = ROOT_DIR / "logs"
PUBLIC_DIR: Final[Path] = APP_DIR / "public"
IMAGES_DIR: Final[Path] = PUBLIC_DIR / "images"

INIT_URL: Final[str] = "/init"
ERROR_URL: Final[str] = "/error"
NOT_FOUND_URL: Final[str] = "/not-found"
SIGN_IN_URL: Final[str] = "/sign-in"

SECRET_KEY: Final[str] = os.environ["SECRET_KEY"]

IS_PRODUCTION: Final[bool] = bool(os.getenv("PRODUCTION"))
