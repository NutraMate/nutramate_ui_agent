"""Kroll API."""

from api import storage

from .automation_engine.kroll_upload_prescription import KrollUploadPrescription
from .exceptions import KrollError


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


__all__ = [
    "send",
]
