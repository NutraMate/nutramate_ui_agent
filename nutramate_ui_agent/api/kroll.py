"""Kroll API."""

import logging
import subprocess
import time
from datetime import datetime
from pathlib import Path

from nutramate_ui_agent.api import storage
from nutramate_ui_agent.utils import is_testing

from .exceptions import KrollError

__all__ = [
    "collect_inbound_data",
    "send",
]

logger = logging.getLogger(__name__)


def _get_executable() -> str:
    path = Path(__file__).parent / "prescription_uploader.exe"
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(path)

    return str(path)


def collect_inbound_data() -> storage.Work:
    """Collect inbound data from Kroll.

    :return: A newly created work containing the inbound data
    :raise: KrollError if collecting inbound data fails
    """
    if is_testing():
        name = f"Mock_Collected_{datetime.now().astimezone().strftime('%Y%m%d%H%M%S')}"
        storage.create(
            name
        )
        data = storage.create_mock_data(name, 3)
        for d in data:
            d.save()

        work = storage.Work(name, data=data)
        time.sleep(1)
        return work

    encoding: str = "utf-8"
    cp = subprocess.run(  # noqa: S603
        [
            _get_executable(),
            "collect",
            "--inbound",
            str(storage.get_inbound_storage_path()),
            "--work",
            str(storage.get_storage_path()),
        ],
        capture_output=True,  # sets stdout/stderr = PIPE for us
        text=True,  # decode bytes -> str using *encoding*
        encoding=encoding,
        check=False,
    )

    lines = cp.stdout.splitlines()  # single pass / no strip-restrip dance
    last_message = lines[-1]

    if cp.returncode == 1:
        e = str(last_message).split(":")[-1].strip()
        raise KrollError(e)

    return storage.load(last_message)


def send(data: storage.Data) -> None:
    """Send data to Kroll.

    :param data: Data to send
    :raise: KrollError if sending data fails
    """
    if is_testing():
        logger.info("Simulating sending data to Kroll: %s", str(data))
        time.sleep(1)
        return

    if data.work_name is None:
        raise ValueError("Work name is required")

    if data.name is None:
        raise ValueError("Data name is required")

    args = [
        _get_executable(),
        "upload",
        "--folder",
        str(storage.get_data_path(data.work_name, data_name=data.name)),
    ]

    if not data.start_over:
        args.append("--no-start-over")

    encoding: str = "utf-8"
    cp = subprocess.run(  # noqa: S603
        args,
        capture_output=True,
        text=True,
        encoding=encoding,
        check=False,
    )

    lines = cp.stdout.splitlines()  # single pass / no strip-restrip dance
    last_message = lines[-1]

    if cp.returncode == 1:
        e = str(last_message).split(":")[-1].strip()
        raise KrollError(e)
