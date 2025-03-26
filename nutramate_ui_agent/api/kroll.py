"""Kroll API."""

from nutramate_ui_agent.api import storage

from .exceptions import KrollError

__all__ = [
    "collect_inbound_data",
    "send",
]


def collect_inbound_data() -> storage.Work:
    """Collect inbound data from Kroll.

    :return: A newly created work containing the inbound data
    :raise: KrollError if collecting inbound data fails
    """
    from .automation_engine.load_inbound_data import CollectInboundData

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
    from .automation_engine.kroll_upload_prescription import KrollUploadPrescription

    # ruff: noqa: ERA001
    # return print(data)

    if data.work_name is None:
        raise RuntimeError("Work name is required")

    if data.name is None:
        raise RuntimeError("Data name is required")

    result = KrollUploadPrescription(
        str(storage.get_data_path(data.work_name, data_name=data.name)), data.start_over
    ).execute()

    if "error" in result:
        raise KrollError(result["error"])
