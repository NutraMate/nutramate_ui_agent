"""Kroll API."""

import logging
import time
from datetime import datetime
from typing import cast

from nutramate_ui_agent.api import storage
from nutramate_ui_agent.utils import is_testing

from .exceptions import KrollError

__all__ = [
    "collect_inbound_data",
    "send",
]

logger = logging.getLogger(__name__)


def _is_testing() -> bool:
    return is_testing()


def collect_inbound_data() -> storage.Work:
    """Collect inbound data from Kroll.

    :return: A newly created work containing the inbound data
    :raise: KrollError if collecting inbound data fails
    """
    if _is_testing():  # pragma: no cover
        work = storage.create(
            f"Mock_Collected_{datetime.now().astimezone().strftime('%Y%m%d%H%M%S')}"
        )
        work = work.replace(
            data=storage.create_mock_data(work.name, 3),
        )
        work.save()
        time.sleep(1)
        return work

    from .automation_engine.load_inbound_data import CollectInboundData

    result = cast(
        "dict[str, str]",
        CollectInboundData(
            inbound_storage_folder=str(storage.get_inbound_storage_path()),
            work_storage_folder=str(storage.get_storage_path()),
        ).execute(),
    )

    if "error" in result:
        raise KrollError(result["error"])

    return storage.load(result["info"])


def send(data: storage.Data) -> None:
    """Send data to Kroll.

    :param data: Data to send
    :raise: KrollError if sending data fails
    """
    if _is_testing():
        logger.info("Simulating sending data to Kroll: %s", str(data))
        time.sleep(1)
        return

    from .automation_engine.kroll_upload_prescription import KrollUploadPrescription

    if data.work_name is None:
        raise ValueError("Work name is required")

    if data.name is None:
        raise ValueError("Data name is required")

    result = cast(
        "dict[str, str]",
        KrollUploadPrescription(
            str(storage.get_data_path(data.work_name, data_name=data.name)),
            data.start_over,
        ).execute(),
    )

    if "error" in result:
        raise KrollError(result["error"])
