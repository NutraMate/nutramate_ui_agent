"""Main entry point of the application."""

import logging
import logging.config
import os
from typing import ClassVar, override

import click
import solara.__main__
import solara.server.settings
from dotenv import load_dotenv

from utils import APP_DIR, LOGS_DIR, ROOT_DIR


class ColoredFormatter(logging.Formatter):
    """Colorize log messages."""

    COLORS: ClassVar[dict[str, str]] = {
        "DEBUG": "\033[94m",  # Blue
        "INFO": "\033[92m",  # Green
        "WARNING": "\033[93m",  # Yellow
        "ERROR": "\033[91m",  # Red
        "CRITICAL": "\033[1;41m",  # Bold Red Background
    }
    RESET: ClassVar[str] = "\033[0m"

    @override
    def format(self, record: logging.LogRecord) -> str:
        log_color = self.COLORS.get(record.levelname, self.RESET)

        record.levelname = f"{log_color}{record.levelname}{self.RESET}"
        record.msg = f"{log_color}{record.msg}{self.RESET}"

        return super().format(record)


class LevelFilter(logging.Filter):
    """Filter log records by level."""

    @override
    def __init__(self, level: int) -> None:
        self.level = level

    @override
    def filter(self, record: logging.LogRecord) -> bool:
        return record.levelno == self.level


FORMATTERS = {
    "simple": {
        "()": "main.ColoredFormatter",
        "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    },
    "detailed": {
        "()": "main.ColoredFormatter",
        "format": (
            "%(asctime)s - %(name)s - %(levelname)s - %(pathname)s:%(lineno)d "
            "- %(message)s"
        ),
    },
}

LEVELS = logging.getLevelNamesMapping()
LEVELS.pop("NOTSET", None)
LEVELS.pop("WARN", None)
LEVELS.pop("FATAL", None)


FILTERS = {
    f"only_{level.lower()}": {
        "()": "main.LevelFilter",
        "level": lvl,
    }
    for level, lvl in LEVELS.items()
}

FILE_HANDLERS = {
    f"{level.lower()}_file": {
        "class": "logging.FileHandler",
        "level": level,
        "formatter": "detailed",
        "filename": LOGS_DIR / f"{level.lower()}.log",
        "mode": "a",
        "filters": [f"only_{level.lower()}"],
    }
    for level in LEVELS
}

LOGGING_CONFIG = {
    "version": 1,
    "formatters": FORMATTERS,
    "filters": FILTERS,
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "level": "DEBUG",
            "formatter": "simple",
            "stream": "ext://sys.stdout",
        },
        "error_console": {
            "class": "logging.StreamHandler",
            "level": "ERROR",
            "formatter": "simple",
            "stream": "ext://sys.stderr",
        },
        **FILE_HANDLERS,
    },
    "loggers": {
        "uvicorn.error": {"level": "ERROR"},
    },
    "root": {
        "level": "INFO",
        "handlers": [
            "console",
            "error_console",
            *FILE_HANDLERS.keys(),
        ],
    },
}


@click.command()
@click.option("--production", is_flag=True, help="Run in production mode")
@click.pass_context
def main(ctx: click.Context, *, production: bool) -> None:
    """Run a Nutramate UI agent."""
    load_dotenv()

    LOGS_DIR.mkdir(exist_ok=True)

    if production:
        os.environ["PRODUCTION"] = "1"
        click.secho("Running in production mode", fg="green")
    else:
        click.secho("Running in development mode", fg="yellow")

    os.environ["PYTHONPATH"] = (
        f"{ROOT_DIR}{os.pathsep}{APP_DIR}{os.pathsep}{os.environ.get('PYTHONPATH', '')}"
    )

    solara.server.settings.theme.show_banner = False
    solara.server.settings.telemetry.mixpanel_enable = False

    ctx.invoke(
        solara.__main__.run,
        app="pages",
        log_config=LOGGING_CONFIG,
        production=production,
    )


if __name__ == "__main__":
    main()
