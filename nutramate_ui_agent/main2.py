"""Main entry point of the application."""

from asyncio import ensure_future
from concurrent.futures import ThreadPoolExecutor
import contextlib
import logging
import logging.config
import os
import shutil
import subprocess
import sys
import time
import webbrowser
from argparse import ArgumentParser
from pathlib import Path
from threading import Thread
from typing import override

import requests
import solara.server.fastapi
import yaml
from dotenv import load_dotenv
from fastapi import FastAPI

from utils.constants import APP_DIR, LOGS_DIR, ROOT_DIR

LOGGING_PATH = Path(__file__).parent / "logging.yml"

logger = logging.getLogger(__name__)


class LevelFilter(logging.Filter):
    """Filter log records by level."""

    @override
    def __init__(self, level: int) -> None:
        self.level = level

    @override
    def filter(self, record: logging.LogRecord) -> bool:
        return record.levelno == self.level


app = FastAPI()
app.mount("/", app=solara.server.fastapi.app)

if __name__ == "__main__":
    load_dotenv()

    logging.config.dictConfig(yaml.safe_load(LOGGING_PATH.read_text()))

    uvicorn_path = shutil.which("uvicorn")
    if uvicorn_path is None:
        raise RuntimeError("uvicorn not found. Please install required packages.")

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
        uvicorn_path,
        "main2:app",
        "--port",
        "8765",
        "--log-config",
        LOGGING_PATH.name,
    ]

    env = {}

    if args.production:
        logging.info("Running in production mode.")

        env["PRODUCTION"] = "1"
    else:
        logging.info("Running in development mode.")

    env["SOLARA_THEME_SHOW_BANNER"] = "False"
    env["PYTHONPATH"] = (
        f"{ROOT_DIR}{os.pathsep}{APP_DIR}{os.pathsep}{env.get('PYTHONPATH', '')}"
    )
    env["SOLARA_APP"] = "pages"

    os.environ.update(env)

    import solara.__main__

    solara.__main__.run(["pages"])
    # import uvicorn

    # uvicorn.run(app, port=8765)

    # url = "http://localhost:8765"

    # def target() -> None:
    #     raise Exception("test")
    #     num_tries = 5
    #     for _ in range(num_tries):
    #         try:
    #             requests.head(url, timeout=1)
    #             break
    #         except requests.exceptions.Timeout:
    #             time.sleep(1)
    #     else:
    #         logger.error("Failed to connect to %s", url)
    #         sys.exit(1)

    #     if not webbrowser.open(url):
    #         logger.error("Failed to open a browser to %s", url)
    #         sys.exit(1)

    # Thread(target=target).start()

    # with contextlib.suppress(KeyboardInterrupt):
    #     subprocess.run(
    #         subprocess_args,
    #         check=True,
    #         cwd=Path(__file__).parent,
    #         env=env,
    #     )
