"""Storage API."""

import json
import logging
import shutil
from collections.abc import Callable, Iterable, Iterator
from datetime import UTC, datetime
from pathlib import Path
from threading import Thread
from typing import (
    ClassVar,
    Literal,
    Self,
    TypedDict,
    cast,
    get_args,
    override,
)

import dateutil.parser
import yaml
from pydantic import (
    BaseModel,
    Field,
    SerializationInfo,
    computed_field,
    field_serializer,
    field_validator,
    model_validator,
)

from nutramate_ui_agent.api.crypto import (
    read_bytes,
    read_text,
    to_encrypted_file_name,
    to_encrypted_path,
    write_text,
)
from nutramate_ui_agent.utils import is_testing, platform
from nutramate_ui_agent.utils.constants import ROOT_DIR
from nutramate_ui_agent.utils.file import File
from nutramate_ui_agent.utils.image import image2pdf
from nutramate_ui_agent.utils.interfaces import Replaceable, RequiredMixin

__all__ = [
    "Data",
    "Doctor",
    "Medicine",
    "Patient",
    "Work",
    "get_archive_path",
    "get_inbound_storage_path",
    "get_storage_path",
]


def get_scanned_storage_path() -> Path:
    """Get the path to the scanned storage directory."""
    path = ROOT_DIR / "scanned_storage"
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_inbound_storage_path() -> Path:
    """Get the path to the inbound storage directory."""
    path = ROOT_DIR / "inbound_storage"
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_storage_path() -> Path:
    """Get the path to the storage directory."""
    path = ROOT_DIR / ("test_storage" if is_testing() else "storage")
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_archive_path() -> Path:
    """Get the path to the archive directory."""
    path = ROOT_DIR / "archive"
    path.mkdir(parents=True, exist_ok=True)
    return path


_SAMPLE_FILE_NAME = "sample.pdf"
_PRESCRIPTION_FILE_NAME = "prescription.json"
_AUTOMATION_PROGRESS_FILE_NAME = "automation_flow_config.yml"

_DEFAULT_DATE = datetime(year=1970, month=1, day=1, tzinfo=UTC)


logger = logging.getLogger(__name__)


class Doctor(RequiredMixin, BaseModel, Replaceable):
    """Doctor for Kroll."""

    title: str = Field(default="", alias="Title")
    first_name: str = Field(default="", alias="First-Name")
    last_name: str = Field(default="", alias="Last-Name")
    suffix: str = Field(default="", alias="Suffix")
    phone: str = Field(default="", alias="Phone")
    fax: str = Field(default="", alias="Fax")
    address: str = Field(default="", alias="Address")

    model_config = {
        "frozen": True,
    }

    @override
    def required_fields(self) -> list[str]:
        return ["first_name", "last_name"]
        # return ["first_name", "last_name", "phone"]  # noqa: ERA001


class Patient(RequiredMixin, BaseModel, Replaceable):
    """Patient for Kroll."""

    first_name: str = Field(default="", alias="First-Name")
    last_name: str = Field(default="", alias="Last-Name")
    phone: str = Field(default="", alias="Phone")
    gender: str = Field(default="", alias="Gender")
    date_of_birth: datetime = Field(default=_DEFAULT_DATE, alias="DOB")
    phn: str = Field(default="", alias="PHN")
    address: str = Field(default="", alias="Address")

    _DATETIME_FORMAT: ClassVar[str] = "%d/%m/%Y"

    model_config = {
        "frozen": True,
    }

    @property
    def full_name(self) -> str:
        """Patient full name."""
        return f"{self.first_name} {self.last_name}".strip()

    @override
    def required_fields(self) -> list[str]:
        return ["first_name", "last_name", "phn"]

    @field_validator("date_of_birth", mode="before")
    @classmethod
    def _parse_date(cls, value: object) -> object:
        if value == "":
            return _DEFAULT_DATE

        if isinstance(value, datetime):
            return value

        if not isinstance(value, str):
            raise TypeError(f"date_of_birth must be a string, got {type(value)}")

        return dateutil.parser.parse(value)

    @field_serializer("date_of_birth")
    def _serialize_date(self, value: datetime, _: SerializationInfo) -> str:
        return value.strftime(self._DATETIME_FORMAT)


MedicineNameType = Literal[
    "Brand Name",
    "Generic Name",
]

MedicineStatus = Literal[
    "Fill",
    "Unfill",
    "Not Disp",
    "Stock Trans",
]


class Medicine(RequiredMixin, BaseModel, Replaceable):
    """Medicine for Kroll."""

    brand_name: str = Field(default="", alias="BrandName")
    generic_name: str = Field(default="", alias="GenericName")
    name_type: MedicineNameType = Field(
        default=get_args(MedicineNameType)[0], alias="NameType"
    )

    din: str = Field(default="", alias="DIN")
    pack_size: str = Field(default="", alias="PackSize")

    strength: str = Field(default="", alias="Strength")
    form: str = Field(default="", alias="Form")
    sig_instruction: str = Field(default="", alias="Sig-Instruction")
    quantity: int = Field(default=1, alias="Quantity")
    refills: int = Field(default=0, alias="Refills")
    days: int = Field(default=1, alias="Days")
    route: str = Field(default="", alias="Route")
    is_special_case: bool = Field(default=False, alias="Special_Case")
    additional_action: str = Field(default="", alias="Additional_Action")
    dispense_in_pack_size: bool = Field(default=False, alias="Disp_In_Pack_Size")
    status: MedicineStatus = Field(
        default=get_args(MedicineStatus)[0], alias="Rx-Status"
    )

    is_seen: bool = Field(default=False, alias="Seen")
    is_deleted: bool = Field(default=False, exclude=True)

    model_config = {
        "frozen": True,
    }

    @model_validator(mode="before")
    @classmethod
    def _remove_empty_strings(cls, values: dict[str, object]) -> dict[str, object]:
        """Remove keys with empty string values from the model,
        so that the fields hold the default values instead.
        """
        removed_keys: set[str] = set()

        for key, value in values.items():
            if value == "":
                removed_keys.add(key)

        for key in removed_keys:
            values.pop(key)

        return values

    @property
    def name(self) -> str:
        """Medicine name."""
        return self.brand_name if self.name_type == "Brand Name" else self.generic_name

    @computed_field(alias="Name")
    def _name(self) -> str:
        return self.name

    @staticmethod
    def get_name_types() -> tuple[str]:
        """Return the name types."""
        return get_args(MedicineNameType)

    @staticmethod
    def get_status_options() -> tuple[str]:
        """Return the status options."""
        return get_args(MedicineStatus)

    @override
    def required_fields(self) -> list[str]:
        return ["name", "sig_instruction"]


AdjudicationDecision = Literal[
    "Ignore", "Fill Later", "Fill Now", "Finalize Work Order"
]


class Data(RequiredMixin, BaseModel, Replaceable):
    """Storage data."""

    name: str | None = Field(default=None, exclude=True)
    work_name: str | None = Field(default=None, exclude=True)

    is_substitution_allowed: bool = Field(default=False, alias="SubstitutionAllowed")
    start_date: datetime = Field(default=_DEFAULT_DATE, alias="Start-Date")
    end_date: datetime = Field(default=_DEFAULT_DATE, alias="End-Date")

    doctor: Doctor = Field(default_factory=Doctor, alias="Doctor-Details")
    patient: Patient = Field(default_factory=Patient, alias="Patient-Details")
    medicines: list[Medicine] = Field(
        default_factory=lambda: cast("list[Medicine]", []), alias="Medicine-Details"
    )
    prescription_date: datetime = Field(
        default_factory=datetime.now, alias="Prescription-Date"
    )
    adjudication_decision: AdjudicationDecision = Field(
        default=get_args(AdjudicationDecision)[0], alias="Adjudication-Decision"
    )
    is_seen: bool = Field(default=False, alias="Seen")

    prescription_file: File = Field(default_factory=File, exclude=True)
    corrected_prescription_file: File = Field(default_factory=File, exclude=True)
    start_over: bool = Field(default=True, alias="StartOver")
    medicine_index: int = Field(default=0, exclude=True)

    model_config = {
        "frozen": True,
    }

    @computed_field(alias="Image-Path")
    def image_path(self) -> str:
        """Get the image path."""
        return str(self.path / self.corrected_prescription_file.name)

    @field_serializer("prescription_date")
    def _serialize_date(self, value: datetime, _: SerializationInfo) -> str:
        return value.strftime("%Y-%m-%d")

    @property
    def title(self) -> str:
        """Get the title of the prescription."""
        return (
            f"{self.patient.full_name} ({self.prescription_file.name.lower()})"
            or self.prescription_file.name
        )

    @property
    def path(self) -> Path:
        """Get the path of the data."""
        if self.name is None:
            raise TypeError("Cannot get the path when the name is not set")

        if self.work_name is None:
            raise TypeError("Cannot get the path when the work name is not set")

        return to_encrypted_path(_get_path(self.work_name) / self.name)

    @property
    def updated_at(self) -> datetime:
        """Get the updated at of the data."""
        return datetime.fromtimestamp(
            to_encrypted_path(self.path / _PRESCRIPTION_FILE_NAME).stat().st_mtime
        ).astimezone()

    @property
    def exists(self) -> bool:
        """Check if the data exists in the storage."""
        if self.name is None or self.work_name is None:
            return False

        return to_encrypted_path(self.path).exists()

    @property
    def is_sent(self) -> bool:
        """Check if the data is sent to Kroll. Returns True even if it failed.
        To check if it was successfully sent, use `is_sent_successfully`.
        """
        if not self.exists:
            return False

        return (self.path / _AUTOMATION_PROGRESS_FILE_NAME).exists()

    @property
    def is_sent_successfully(self) -> bool:
        """Check if sending data was successful."""
        if not self.is_sent:
            return False

        path = self.path / _AUTOMATION_PROGRESS_FILE_NAME

        return cast("bool", yaml.safe_load(path.read_text())["doc_status"])

    @property
    def is_sent_unsuccessfully(self) -> bool:
        """Check if sending data was unsuccessful."""
        return self.is_sent and not self.is_sent_successfully

    @override
    def required_fields(self) -> list[str]:
        return (
            self.doctor.required_fields()
            + self.patient.required_fields()
            + ([] if len(self.medicines) == 0 else self.medicines[0].required_fields())
        )

    @override
    def are_required_filled(self) -> bool:
        return all(
            (
                self.doctor.are_required_filled(),
                self.patient.are_required_filled(),
                all(
                    m.are_required_filled() for m in self.medicines if not m.is_deleted
                ),
            )
        )

    @override
    def get_missing_fields(self) -> list[str]:
        return (
            [f"patient_{f}" for f in self.patient.get_missing_fields()]
            + [f"doctor_{f}" for f in self.doctor.get_missing_fields()]
            + [
                f"medicine_{i + 1}_{f}"
                for i, m in enumerate(self.medicines)
                if not m.is_deleted
                for f in m.get_missing_fields()
            ]
        )

    @staticmethod
    def get_adjudication_decision_options() -> tuple[str]:
        """Return the adjudication decision options.

        :return: The adjudication decision options
        """
        return get_args(AdjudicationDecision)

    def save(self) -> Self:
        """Save data to work.

        :return: This data instance for chaining
        """
        self.path.mkdir(parents=True, exist_ok=True)

        write_text(
            self.path / _PRESCRIPTION_FILE_NAME,
            self.model_dump_json(by_alias=True, indent=4),
        )

        logger.info("Data %s saved: %s", self.title, self.path)

        return self

    def delete(self) -> None:
        """Delete data from work."""
        shutil.rmtree(self.path)
        logger.info("Data %s deleted: %s", self.title, self.path)


class Work(Replaceable):
    """Work data."""

    _path: Path | None
    _data: list[Data | None]

    @override
    def __init__(
        self,
        name: str,
        *,
        data: Iterable[Data | None],
    ) -> None:
        super().__init__()
        self._path = _get_path(name) if len(name.strip()) > 0 else None
        self._data = list(data)

    @property
    def path(self) -> Path:
        """Get the path of the work."""
        if self._path is None:
            raise ValueError("Name is not set")

        return self._path

    @property
    def data(self) -> Iterable[Data]:
        """Get the data of the work."""
        return [d for d in self._data if d is not None]

    @property
    def all_data(self) -> Iterable[Data | None]:
        """Get all data of the work, including loading data."""
        return self._data

    @property
    def name(self) -> str:
        """Get the name of the work."""
        return self.path.name

    @property
    def updated_at(self) -> datetime:
        """Get the updated at of the work."""
        latest = self.path.stat().st_mtime
        for d in self.data:
            latest = max(latest, d.updated_at.timestamp())

        return datetime.fromtimestamp(latest).astimezone()

    def append(self, value: Data) -> None:
        """Append a data to the work.

        :param data: The data to append.
        """
        self._data.append(value)

    def save(self) -> Self:
        """Save the work to storage.

        :return: This work instance for chaining
        """
        if len(self) == 0:
            return self

        for d in self.data:
            d.save()

        logger.info("Work %s saved: %s", self.name, self._path)

        return self

    def clear_data(self) -> None:
        """Clear all prescriptions from this work."""
        for d in self.path.iterdir():
            shutil.rmtree(d)

        self._data = []

        logger.info("Removed all prescriptions from work %s: %s", self.name, self._path)

    @override
    def replace(self, **changes: object) -> Self:
        name = changes.get("name", self.name)
        data = changes.get("data", self._data)

        if not isinstance(name, str):
            raise TypeError(f"name must be a string, got {type(name)}")

        if not isinstance(data, list):
            raise TypeError(f"data must be a list, got {type(data)}")

        data = cast("list[object]", data)

        for i, d in enumerate(data):
            if not isinstance(d, Data) and d is not None:
                raise TypeError(
                    f"data must be a list[Data | None], got {type(d)} for index {i}"
                )

        return type(self)(name=name, data=cast("list[Data | None]", data))

    def is_loading_at(self, index: int) -> bool:
        """Check if a data is loading at the given index."""
        return self._data[index] is None

    def num_loading_data(self) -> int:
        """Return the number of data that is currently loading."""
        return len([d for d in self._data if d is None])

    def num_loaded_data(self) -> int:
        """Return the number of data that has been loaded."""
        return len(self._data) - self.num_loading_data()

    @override
    def __str__(self) -> str:
        return f"Work(name='{self.name}', data={self.data})"

    @override
    def __repr__(self) -> str:
        return str(self)

    @override
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Work):
            return False

        return self.name == other.name and self.data == other.data

    def __len__(self) -> int:
        """Get the number of total data including not loaded data."""
        return self.num_loaded_data()

    def __getitem__(self, index: int) -> Data:
        """Get the data at the specific index.

        :return: The data.
        :raises: RuntimeError if data with the given index hasn't loaded yet.
        """
        d = self._data[index]
        if d is None:
            raise RuntimeError(f"Data with index '{index}' hasn't loaded yet.")

        return d

    def __setitem__(self, index: int, value: Data) -> None:
        """Set the data at a specific index."""
        self._data[index] = value

    def __delitem__(self, index: int) -> None:
        """Delete the data at a specific index."""
        del self._data[index]

    def insert(self, index: int, value: Data) -> None:
        """Insert the data at a specific index."""
        self._data.insert(index, value)

    def __iter__(self) -> Iterator[Data]:
        """Return the iterator of loaded data instances."""
        return iter([d for d in self._data if d is not None])


def _is_empty(path: Path) -> bool:
    return not any(path.glob("*"))


def _get_path(name: str) -> Path:
    if len(name.strip()) == 0:
        raise ValueError("Work name cannot be empty")

    return get_storage_path() / name


def get_data_path(name: str, *, data_name: str, create: bool = True) -> Path:
    """Get the path of a data.

    :param name: Name of the work
    :param data_name: Name of the data
    :param create: Whether to create the path if it does not exist
    :returns: Path
    """
    path = to_encrypted_path(_get_path(name) / data_name)

    if create:
        path.mkdir(parents=True, exist_ok=True)

    return path


def has_data(name: str, *, data_name: str) -> bool:
    """Check if a data exists.

    :param name: Name of the work
    :param data_name: Name of the data
    :returns: Whether the data exists
    """
    return get_data_path(name, data_name=data_name, create=False).exists()


def get_sample_path(name: str, *, data_name: str) -> Path:
    return to_encrypted_path(
        get_data_path(name, data_name=data_name) / _SAMPLE_FILE_NAME
    )


def get_data_file_path(name: str, *, data_name: str) -> Path:
    """Get the path of a data file.

    :param name: Name of the work
    :param data_name: Name of the data
    :returns: Path
    """
    return to_encrypted_path(get_data_path(name, data_name=data_name) / data_name)


def get_automation_progress_file_path(name: str, *, data_name: str) -> Path:
    """Get the path of the automation progress file.

    :param name: Name of the work
    :param data_name: Name of the data
    :returns: Path
    """
    return get_data_path(name, data_name=data_name) / _AUTOMATION_PROGRESS_FILE_NAME


def has(name: str) -> bool:
    """Check if a work exists.

    :param name: Name of the work
    :returns: Whether the work exists
    """
    return _get_path(name).exists()


def _get_empty_data(name: str, *, image_path: Path) -> Data:
    data = image2pdf(read_bytes(image_path))
    return Data(
        name=image_path.name,
        work_name=name,
        prescription_file=File(
            name=image_path.name,
            size=to_encrypted_path(image_path).stat().st_size,
            type_=image_path.suffix,
            data=data,
        ),
        corrected_prescription_file=File(
            name=to_encrypted_file_name(_SAMPLE_FILE_NAME),
            size=len(data),
            type_="application/pdf",
            data=data,
        ),
    )

def _fix_corrupted_data(d: Path, work_name: str) -> None:
    logger.info("Found corrupted data '%s' from work '%s': %s", d.name, work_name, d)

    data_file_path = get_data_file_path(work_name, data_name=d.name)
    if data_file_path.exists():
        _get_empty_data(work_name, image_path=data_file_path).save()
        logger.info("Saved empty data '%s' to work '%s': %s", d.name, work_name, d)
    else:
        shutil.rmtree(d)
        logger.info(
            "Removed corrupted data '%s' from work '%s': %s", d.name, work_name, d
        )

def load(name: str) -> Iterable[Data]:
    """Load a work from storage.

    :param name: Name of the work
    :returns: The loaded work
    :raises ValueError: If the work with the given name does not exist
    """
    path = _get_path(name)
    if not has(name):
        raise ValueError(f"Work '{name}' does not exist")

    def get_prescription_path(d: Path) -> Path:
        return to_encrypted_path(d / _PRESCRIPTION_FILE_NAME)

    def get_sample_path(d: Path) -> Path:
        return to_encrypted_path(d / _SAMPLE_FILE_NAME)

    def load_data(d: Path) -> Data:
        prescription_path = get_prescription_path(d)
        sample_path = get_sample_path(d)

        return Data(
            **json.loads(
                read_text(prescription_path),
            ),
            prescription_file=File(
                name=d.name,
                data=to_encrypted_path(d / d.name),
                size=to_encrypted_path(d / d.name).stat().st_size,
                type_=d.suffix,
            ),
            corrected_prescription_file=File(
                name=to_encrypted_file_name(_SAMPLE_FILE_NAME),
                data=sample_path,
                size=sample_path.stat().st_size,
                type_="application/pdf",
            ),
            work_name=name,
            name=d.name,
        )

    data_paths = [
        d for d in sorted(
            path.iterdir(),
            key=(
                lambda d: d.stat().st_birthtime
                if platform.get() == platform.OperatingSystem.WINDOWS
                else d.name
            ),
        ) if not _is_empty(d) and not d.is_file()
    ]

    if len(data_paths) == 0:
        return Work(
            name,
            data=[],
        )

    for d in data_paths:
        if not get_prescription_path(d).exists() or not get_sample_path(d).exists():
            _fix_corrupted_data(d, name)
            continue

    for d in data_paths:
        yield load_data(d)


class WorkMetadata(TypedDict):
    name: str
    num_documents: int
    updated_at: datetime


def load_all() -> Iterable[WorkMetadata]:
    """Load all works from storage."""
    for work_dir in get_storage_path().iterdir():
        if work_dir.is_file():
            continue

        latest = work_dir.stat().st_mtime
        count = 0
        for d in work_dir.iterdir():
            latest = max(latest, d.stat().st_mtime)
            count += 1

        yield WorkMetadata(
            name=work_dir.name,
            num_documents=count,
            updated_at=datetime.fromtimestamp(latest).astimezone(),
        )

def create(name: str) -> WorkMetadata:
    """Create a new work.

    :param name: Name of the work
    :returns: The created work
    :raises ValueError: If the work with the given name already exists
    :raises ValueError: If the work name is empty
    """
    if has(name):
        raise ValueError(f"Work '{name}' already exists")

    if len(name.strip()) == 0:
        raise ValueError("Work name cannot be empty")

    path = _get_path(name)
    path.mkdir(parents=True, exist_ok=True)

    logger.info("Work %s created: %s", name, path)

    return {
        "name": name,
        "num_documents": 0,
        "updated_at": datetime.now().astimezone(),
    }

def delete(name: str) -> None:
    """Delete a work from storage.

    :param name: Name of the work
    :raises ValueError: If the work with the given name does not exist
    """
    path = _get_path(name)
    if not has(name):
        raise ValueError(f"Work '{name}' does not exist")

    shutil.rmtree(path)
    logger.info("Work '%s' deleted: %s", name, path)


def archive(name: str) -> None:
    """Archive a work from storage.

    :param name: Name of the work
    :raises ValueError: If the work with the given name does not exist
    """
    path = _get_path(name)
    if not has(name):
        raise ValueError(f"Work '{name}' does not exist")

    shutil.copytree(path, get_archive_path() / name, dirs_exist_ok=True)
    logger.info("Work '%s' archived: %s", name, path)


def create_mock_data(work_name: str, data_len: int) -> list[Data]:
    """Create mock data for a work.

    :param data_len: The length of the data to create.

    :returns: The created mock data
    """
    return [
        Data(
            name=str(i),
            work_name=work_name,
            prescription_file=File(
                name=str(i), data=b"invalid", size=5, type_="application/pdf"
            ),
            corrected_prescription_file=File(
                name=get_sample_path(work_name, data_name=str(i)).name,
                data=b"invalid",
                size=5,
                type_="application/pdf",
            ),
        )
        for i in range(data_len)
    ]
