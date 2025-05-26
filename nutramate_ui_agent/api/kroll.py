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


def collect_inbound_data() -> storage.Work:
    """Collect inbound data from Kroll.

    :return: A newly created work containing the inbound data
    :raise: KrollError if collecting inbound data fails
    """
    if is_testing():
        work = storage.create(
            f"Mock_Collected_{datetime.now().astimezone().strftime('%Y%m%d%H%M%S')}"
        )
        work = work.replace(
            data=storage.create_mock_data(work.name, 3),
        )
        work.save()
        time.sleep(1)
        return work

    path = Path(__file__).parent / "inbound_data_collector.exe"
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(path)

    try:
        result = subprocess.run(  # noqa: S603
            [
                str(path),
                "collect",
                "--inbound-folder",
                str(storage.get_inbound_storage_path()),
                "--storage-folder",
                str(storage.get_storage_path()),
            ],
            text=True,
            check=True,
            capture_output=True,
        )
    except subprocess.CalledProcessError as e:
        raise KrollError(e.stderr) from e

    return storage.load(result.stdout.strip())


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

    path = Path(__file__).parent / "prescription_uploader.exe"
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(path)

    args = [
        str(path),
        "upload",
        "--folder",
        str(storage.get_data_path(data.work_name, data_name=data.name)),
    ]

    if data.start_over:
        args.append("--start-over")

    try:
        subprocess.run(  # noqa: S603
            args,
            capture_output=True,
            text=True,
            check=True,
        )
    except subprocess.CalledProcessError as e:
        raise KrollError(e.stderr) from e
