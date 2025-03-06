"""Storage API."""

import json
import logging
import shutil
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from components.inputs import File
from utils import STORAGE_DIR

from . import kroll

STORAGE_DIR.mkdir(parents=True, exist_ok=True)

PDF_FILE_NAME = "sample.pdf"
_PRESCRIPTION_FILE_NAME = "prescription.json"


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Work:
    """Work data."""

    path: Path
    data: Iterable[kroll.Data]
    updated_at: datetime

    @property
    def name(self) -> str:
        """Get the name of the work."""
        return self.path.name


def _get_updated_at(path: Path) -> datetime:
    return datetime.fromtimestamp(path.stat().st_mtime).astimezone()


def get_path(name: str) -> Path:
    """Get the path of a work.

    :param name: Name of the work
    :returns: Path
    """
    return STORAGE_DIR / name


def get_prescription_path(name: str, prescription_name: str) -> Path:
    """Get the path of a prescription.

    :param name: Name of the work
    :param prescription_name: Name of the prescription
    :returns: Path
    """
    path = get_path(name) / prescription_name
    path.mkdir(parents=True, exist_ok=True)
    return path


def load(name: str) -> Work:
    """Load a work from storage.

    :param name: Name of the work
    :returns: Work
    """
    path = get_path(name)

    return Work(
        path=path,
        data=[
            kroll.Data.from_json(
                json.loads(
                    (d / _PRESCRIPTION_FILE_NAME).read_text(),
                ),
                prescription_file=File(
                    name=PDF_FILE_NAME,
                    data=d / PDF_FILE_NAME,
                    size=d.stat().st_size,
                    type="application/pdf",
                ),
            )
            for d in path.iterdir()
            if d.glob("*")
        ],
        updated_at=_get_updated_at(path),
    )


def load_all() -> Iterable[Work]:
    """Load all works from storage."""
    for work_dir in STORAGE_DIR.iterdir():
        if not work_dir.glob("*"):
            continue

        yield load(work_dir.name)


def save(data: kroll.Data) -> None:
    """Save data to storage.

    :param data: Data to save
    """
    path = (
        get_prescription_path(data.work_name, data.prescription_name)
        / _PRESCRIPTION_FILE_NAME
    )
    path.write_text(json.dumps(data.to_json(), indent=4))

    logger.info("Prescription saved: %s", path)


def create(name: str) -> Work:
    """Create a new work.

    :param name: Name of the work
    :returns: The created work
    """
    path = get_path(name)
    path.mkdir(parents=True, exist_ok=True)
    return Work(
        path=path,
        data=[],
        updated_at=_get_updated_at(path),
    )


def delete(name: str) -> None:
    """Delete a work.

    :param name: Name of the work
    """
    shutil.rmtree(get_path(name))


__all__ = [
    "Work",
    "create",
    "get_path",
    "get_prescription_path",
    "load",
    "load_all",
    "save",
]
