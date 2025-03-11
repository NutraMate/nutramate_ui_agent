"""Constants for the application."""

import os
from pathlib import Path
from typing import Final

APP_DIR: Final[Path] = Path(__file__).parent.parent
ROOT_DIR: Final[Path] = APP_DIR.parent
LOGS_DIR: Final[Path] = ROOT_DIR / "logs"
STORAGE_DIR: Final[Path] = ROOT_DIR / "storage"

IS_PRODUCTION: Final[bool] = bool(os.getenv("PRODUCTION"))

__all__ = ["APP_DIR", "IS_PRODUCTION", "LOGS_DIR", "ROOT_DIR", "STORAGE_DIR"]
