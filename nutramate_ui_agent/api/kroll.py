"""Kroll API."""
import logging
import os.path
import subprocess

from api import storage
from utils import APP_DIR, IS_PRODUCTION

from .upload_prescription import upload
from .exceptions import KrollError

DEFAULT_FLOW_CONFIG = APP_DIR / "configs" / "patient_prescription_uploader_flow.yml"


logger = logging.getLogger(__name__)


def send(data: storage.Data) -> None:
    """Send data to Kroll.

    :param data: Data to send
    :raise: KrollError if sending data fails
    """
    # ruff: noqa: ERA001
    # return print(data)

    result = upload(data.path, start_over=True)

    if "error" in result:
        raise KrollError(result["error"])


__all__ = [
    "send",
]
