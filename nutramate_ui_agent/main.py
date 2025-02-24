"""Main entry point of the application."""

import contextlib
import logging
import os
import shutil
import subprocess
import sys
from argparse import ArgumentParser
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import override

from dotenv import load_dotenv

from utils import APP_DIR, LOGS_DIR, ROOT_DIR


class LevelFilter(logging.Filter):
    """Filter log records by level."""

    @override
    def __init__(self, level: int) -> None:
        self.level = level

    @override
    def filter(self, record: logging.LogRecord) -> bool:
        return record.levelno == self.level


if __name__ == "__main__":
    load_dotenv()

    solara_path = shutil.which("solara")
    if solara_path is None:
        raise RuntimeError("solara not found. Please install solara.")

    parser = ArgumentParser()
    parser.add_argument(
        "--production",
        default=False,
        action="store_true",
        help="Run in production mode",
    )

    args = parser.parse_args()

    LOGS_DIR.mkdir(exist_ok=True)

    subprocess_args = [
        solara_path,
        "run",
        "pages",
        "--log-config",
        "logging.yml",
    ]

    if args.production:
        subprocess_args.append("--production")
        subprocess_args.extend(["--host", "0.0.0.0"])  # noqa: S104

    env = os.environ.copy()
    env["SOLARA_THEME_SHOW_BANNER"] = "False"
    env["PYTHONPATH"] = (
        f"{ROOT_DIR}{os.pathsep}{APP_DIR}{os.pathsep}{env.get('PYTHONPATH', '')}"
    )

    start = datetime.now(UTC)

    with contextlib.suppress(KeyboardInterrupt):
        subprocess.run(  # noqa: S603
            subprocess_args,
            check=True,
            cwd=Path(__file__).parent,
            env=env,
        )

    if datetime.now(UTC) - start < timedelta(seconds=1):
        sys.stderr.write(
            "Solara exited unexpectedly. "
            "Check the console output with running `solara run pages` "
            "to see the traceback.\n"
        )
        sys.exit(1)
