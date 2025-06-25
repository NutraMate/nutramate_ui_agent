"""Main entry point of the application."""

import contextlib
import logging
import logging.config
import os
import sys
import traceback
from http import HTTPStatus
from pathlib import Path
from types import TracebackType
from typing import ClassVar, TypedDict, override

import click
import solara.__main__
import solara.server.app
import solara.server.settings
from colorama import Back, Fore, Style, init
from dotenv import load_dotenv
from fastapi import FastAPI, Response
from fastapi.responses import RedirectResponse

from nutramate_ui_agent.utils.constants import (
    APP_DIR,
    LOGS_DIR,
    NOT_FOUND_URL,
    ROOT_DIR,
)

APP_SCRIPT_NAME = "pages"

init(autoreset=True)


class ClassPathMixin:
    """Mixin to get the class path of a class."""

    @classmethod
    def get_class_path(cls) -> str:
        """Get the class path of the class."""
        return f"{APP_DIR.name}.{Path(__file__).stem}.{cls.__name__}"


class FileFormatter(logging.Formatter, ClassPathMixin):
    """Format log messages to a file."""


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

    @override
    def formatException(
        self,
        ei: tuple[type[BaseException], BaseException, TracebackType | None]
        | tuple[None, None, None],
    ) -> str:
        exc_text = "".join(traceback.format_exception(*ei))
        return f"{self.COLORS['ERROR']}{exc_text}{Style.RESET_ALL}"


class LevelFilter(logging.Filter, ClassPathMixin):
    """Filter log records by level."""

    @override
    def __init__(self, level: int) -> None:
        super().__init__()
        self.level = level

    @override
    def filter(self, record: logging.LogRecord) -> bool:
        return record.levelno == self.level


Formatter = TypedDict(
    "Formatter",
    {
        "class": str,
        "format": str,
    },
)


FORMATTERS: dict[str, Formatter] = {
    "console": {
        "class": ColoredFormatter.get_class_path(),
        "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    },
    "file": {
        "class": FileFormatter.get_class_path(),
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


Filter = TypedDict(
    "Filter",
    {
        "class": str,
        "level": str,
    },
)


FILTERS: dict[str, Filter] = {
    f"only_{level.lower()}": {
        "class": LevelFilter.get_class_path(),
        "level": str(lvl),
    }
    for level, lvl in LEVELS.items()
}


FileHandler = TypedDict(
    "FileHandler",
    {
        "class": str,
        "level": str,
        "formatter": str,
        "filename": str,
        "mode": str,
        "filters": list[str],
    },
)


FILE_HANDLERS: dict[str, FileHandler] = {
    f"{level.lower()}_file": {
        "class": "logging.FileHandler",
        "level": level,
        "formatter": "file",
        "filename": str(LOGS_DIR / f"{level.lower()}.log"),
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
            "level": "INFO",
            "formatter": "console",
            "stream": "ext://sys.stdout",
        },
        "error_console": {
            "class": "logging.StreamHandler",
            "level": "ERROR",
            "formatter": "console",
            "stream": "ext://sys.stderr",
        },
        **FILE_HANDLERS,
    },
    "root": {
        "level": "DEBUG",
        "handlers": [
            "console",
            "error_console",
            *FILE_HANDLERS.keys(),
        ],
    },
}


def _create_app() -> FastAPI:
    import solara.server.fastapi

    solara_app = solara.server.fastapi.app

    app = FastAPI()
    app.mount("/", solara_app)

    @solara_app.exception_handler(HTTPStatus.NOT_FOUND)
    async def _(*_: object) -> Response:
        return RedirectResponse(url=NOT_FOUND_URL)

    return app


def _run_production(*, host: str, port: int, open_browser: bool) -> None:
    import time
    from threading import Thread

    import uvicorn

    app = _create_app()

    server = uvicorn.Server(
        uvicorn.Config(
            app=app,
            log_config=LOGGING_CONFIG,
            host=host,
            port=port,
        )
    )

    server_failed = False
    browser_error: Exception | None = None

    def target() -> None:
        import webbrowser

        while not server_failed and not server.started:
            time.sleep(0.1)

        if server_failed:
            return

        browser = webbrowser.get()
        url = f"http://{host}:{port}"

        try:
            click.secho(f"Opening the browser at {url}", fg="green")
            browser.open(url)
        except webbrowser.Error as e:
            nonlocal browser_error
            browser_error = e
            server.should_exit = True

    if open_browser:
        Thread(target=target, daemon=True).start()

    try:
        server.run()
    except Exception:  # noqa: BLE001
        server_failed = True
        click.secho("Failed to start the application", err=True, fg="red")
        click.secho(traceback.format_exc(), err=True, fg="red")
        sys.exit(1)

    if browser_error is not None:
        click.secho("Failed to open the browser", err=True, fg="red")
        click.secho(traceback.format_exception(browser_error), err=True, fg="red")
        sys.exit(1)


@click.command()
@click.option("--production", is_flag=True, help="Run in production mode")
@click.option("--stress-test", is_flag=True, help="Run for stress testing")
@click.option("--no-encryption", is_flag=True, help="Do not encrypt storage")
@click.option("--host", "-h", default="localhost", help="Host to run the server on")
@click.option("--port", "-p", default=8765, help="Port to run the server on")
@click.option(
    "--open-browser",
    is_flag=True,
    help="Open the browser. This is True in production mode.",
)
@click.pass_context
def main(  # noqa: PLR0913
    ctx: click.Context,
    *,
    production: bool,
    stress_test: bool,
    no_encryption: bool,
    host: str,
    port: int,
    open_browser: bool,
) -> None:
    """Run a Nutramate UI agent."""
    os.chdir(APP_DIR)

    if not load_dotenv():
        raise RuntimeError("Failed to load environment variables")

    LOGS_DIR.mkdir(exist_ok=True)
    logging.config.dictConfig(LOGGING_CONFIG)

    if production:
        os.environ["PRODUCTION"] = "1"
        click.secho(f"Running in production mode at http://{host}:{port}", fg="green")
    elif stress_test:
        os.environ["STRESS_TEST"] = "1"
        click.secho(
            f"Running in stress testing mode at http://{host}:{port}", fg="yellow"
        )
    else:
        click.secho(f"Running in development mode at http://{host}:{port}", fg="yellow")

    if no_encryption:
        click.secho("Encryption disabled", fg="yellow")
    else:
        os.environ["ENCRYPTION"] = "1"
        click.secho("Encryption enabled", fg="green")

    sys.path.extend([str(ROOT_DIR), str(APP_DIR)])

    solara.server.settings.theme.show_banner = False
    solara.server.settings.telemetry.mixpanel_enable = False

    solara.server.app.apps["__default__"] = solara.server.app.AppScript(APP_SCRIPT_NAME)

    with contextlib.suppress(KeyboardInterrupt):
        if production:
            _run_production(host=host, port=port, open_browser=open_browser)
        else:
            ctx.invoke(
                solara.__main__.run,
                app=APP_SCRIPT_NAME,
                port=port,
                log_config=LOGGING_CONFIG,
                auto_restart=True,
            )


if __name__ == "__main__":
    main()
