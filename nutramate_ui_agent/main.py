"""Main entry point of the application."""

import logging
import logging.config
import os
from typing import ClassVar, TypedDict, override

import click
import solara.__main__
import solara.server.settings
from colorama import Back, Fore, Style, init
from dotenv import load_dotenv

from utils import APP_DIR, LOGS_DIR, ROOT_DIR

init(autoreset=True)


class ClassPathMixin:
    """Mixin to get the class path of a class."""

    @classmethod
    def get_class_path(cls) -> str:
        """Get the class path of the class."""
        return f"{cls.__module__}.{cls.__name__}"


class ColoredFormatter(logging.Formatter, ClassPathMixin):
    """Colorize log messages."""

    COLORS: ClassVar[dict[str, str]] = {
        "DEBUG": Fore.BLUE,
        "INFO": Fore.GREEN,
        "WARNING": Fore.YELLOW,
        "ERROR": Fore.RED,
        "CRITICAL": Style.BRIGHT + Back.RED + Fore.WHITE,
    }

    @override
    def format(self, record: logging.LogRecord) -> str:
        log_color = self.COLORS.get(record.levelname, "")

        record.levelname = f"{log_color}{record.levelname}{Style.RESET_ALL}"
        record.msg = f"{log_color}{record.msg}{Style.RESET_ALL}"

        return super().format(record)


class LevelFilter(logging.Filter, ClassPathMixin):
    """Filter log records by level."""

    @override
    def __init__(self, level: int) -> None:
        self.level = level

    @override
    def filter(self, record: logging.LogRecord) -> bool:
        return record.levelno == self.level


class Formatter(TypedDict):
    """Log formatter."""

    class_: str
    format: str


FORMATTERS: dict[str, Formatter] = {
    "simple": {
        "class": ColoredFormatter.get_class_path(),
        "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    },
    "detailed": {
        "class": ColoredFormatter.get_class_path(),
        "format": (
            "%(asctime)s - %(name)s - %(levelname)s - %(pathname)s:%(lineno)d "
            "- %(message)s"
        ),
    },
}

LEVELS = logging.getLevelNamesMapping()
LEVELS.pop("NOTSET")
LEVELS.pop("WARN")
LEVELS.pop("FATAL")


class Filter(TypedDict):
    """Log filter."""

    class_: str
    level: str


FILTERS: dict[str, Filter] = {
    f"only_{level.lower()}": {
        "class": LevelFilter.get_class_path(),
        "level": lvl,
    }
    for level, lvl in LEVELS.items()
}


class FileHandler(TypedDict):
    """Log file handler."""

    class_: str
    level: str
    formatter: str
    filename: str
    mode: str
    filters: list[str]


FILE_HANDLERS: dict[str, FileHandler] = {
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
    logging.config.dictConfig(LOGGING_CONFIG)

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
        auto_restart=not production,
    )


if __name__ == "__main__":
    main()
