"""Kroll API."""

from api import storage

from .automation_engine.kroll_upload_prescription import KrollUploadPrescription
from .automation_engine.load_inbound_data import CollectInboundData
from .exceptions import KrollError

__all__ = [
    "send",
]


def collect_inbound_data() -> storage.Work:
    """Collect inbound data from Kroll.

    :return: A newly created work containing the inbound data
    :raise: KrollError if collecting inbound data fails
    """
    result = CollectInboundData(
        inbound_storage_folder=str(storage.get_inbound_storage_path()),
        work_storage_folder=str(storage.get_storage_path()),
    ).execute()

    if "error" in result:
        raise KrollError(result["error"])

    return storage.load(result["info"])


def send(data: storage.Data) -> None:
    """Send data to Kroll.

    :param data: Data to send
    :raise: KrollError if sending data fails
    """
    # ruff: noqa: ERA001
    # return print(data)

    result = KrollUploadPrescription(
        storage.get_data_path(data.work_name, data_name=data.name), data.start_over
    ).execute()

    if "error" in result:
        raise KrollError(result["error"])
