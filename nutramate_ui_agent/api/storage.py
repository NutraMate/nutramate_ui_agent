"""Storage API."""

import json
import logging
from collections.abc import AsyncIterable, Iterable, Iterator, MutableSequence
from datetime import UTC, datetime
from pathlib import Path
from typing import (
    ClassVar,
    Literal,
    Self,
    cast,
    get_args,
    overload,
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

from nutramate_ui_agent.api.rpc.file_system import (
    copy,
    exists,
    is_empty,
    is_file,
    listdir,
    mkdir,
    read_bytes,
    read_text,
    remove,
    root_dir,
    size,
    time_updated,
    write_bytes,
    write_text,
)
from nutramate_ui_agent.api.session import get_client_id
from nutramate_ui_agent.utils import platform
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


async def get_scanned_storage_path() -> Path:
    """Get the path to the scanned storage directory."""
    path = await root_dir() / "scanned_storage"
    await mkdir(path, exist_ok=True)
    return path


async def get_inbound_storage_path() -> Path:
    """Get the path to the inbound storage directory."""
    path = await root_dir() / "inbound_storage"
    await mkdir(path, exist_ok=True)
    return path


async def get_storage_path() -> Path:
    """Get the path to the storage directory."""
    path = await root_dir() / "storage"
    await mkdir(path, exist_ok=True)
    return path


async def get_archive_path() -> Path:
    """Get the path to the archive directory."""
    path = await root_dir() / "archive"
    await mkdir(path, exist_ok=True)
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
    async def image_path(self) -> str:
        """Get the image path."""
        return str(await self.path() / self.corrected_prescription_file.name)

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

    async def path(self) -> Path:
        """Get the path of the data."""
        if self.name is None:
            raise TypeError("Cannot get the path when the name is not set")

        if self.work_name is None:
            raise TypeError("Cannot get the path when the work name is not set")

        return await _get_path(self.work_name) / self.name

    async def updated_at(self) -> datetime:
        """Get the updated at of the data."""
        path = await self.path() / _PRESCRIPTION_FILE_NAME
        return await time_updated(path)

    async def exists(self) -> bool:
        """Check if the data exists in the storage."""
        if self.name is None or self.work_name is None:
            return False

        return await exists(await self.path())

    async def is_sent(self) -> bool:
        """Check if the data is sent to Kroll. Returns True even if it failed.
        To check if it was successfully sent, use `is_sent_successfully`.
        """
        if not await self.exists():
            return False

        return await exists(await self.path() / _AUTOMATION_PROGRESS_FILE_NAME)

    async def is_sent_successfully(self) -> bool:
        """Check if sending data was successful."""
        if not await self.is_sent():
            return False

        path = await self.path() / _AUTOMATION_PROGRESS_FILE_NAME

        return cast("bool", yaml.safe_load(await read_text(path))["sent_successfully"])

    async def is_sent_unsuccessfully(self) -> bool:
        """Check if sending data was unsuccessful."""
        return await self.is_sent() and not await self.is_sent_successfully()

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

    async def save(self) -> None:
        """Save data to work."""
        path = await self.path()
        await mkdir(path)

        await write_text(
            path / _AUTOMATION_PROGRESS_FILE_NAME,
            self.model_dump_json(by_alias=True, indent=4),
        )

        if self.prescription_file.size > 0:
            await write_bytes(
                path / self.prescription_file.name,
                self.prescription_file.data,
            )

        if self.corrected_prescription_file.size > 0:
            await write_bytes(
                path / self.corrected_prescription_file.name,
                self.corrected_prescription_file.data,
            )

        logger.info(
            "Data '%s' saved to client '%s': %s", self.title, get_client_id(), path
        )

    async def delete(self) -> None:
        """Delete data from work."""
        path = await self.path()
        await remove(path)

        logger.info(
            "Data '%s' deleted for client '%s': %s", self.title, get_client_id(), path
        )


class Work(Replaceable, MutableSequence[Data]):
    """Work data."""

    @override
    def __init__(
        self,
        name: str,
        *,
        data: Iterable[Data],
    ) -> None:
        super().__init__()
        self._name = name
        self._data = list(data)

    async def path(self) -> Path:
        """Get the path of the work."""
        if len(self._name.strip()) == 0:
            raise ValueError("Name is not set")

        return await _get_path(self._name)

    @property
    def data(self) -> Iterable[Data]:
        """Get the data of the work."""
        return self._data

    @property
    def name(self) -> str:
        """Get the name of the work."""
        if len(self._name.strip()) == 0:
            raise ValueError("Name is not set")

        return self._name

    async def updated_at(self) -> datetime:
        """Get the updated at of the work."""
        path = await self.path()
        latest = await time_updated(path)
        for d in self.data:
            latest = max(latest, await time_updated(await d.path()))

        return latest

    @override
    def append(self, value: Data) -> None:
        """Append a data to the work.

        :param data: The data to append.
        """
        self._data.append(value)

    async def save(self) -> None:
        """Save the work to storage."""
        if len(self) == 0:
            return

        for d in self.data:
            await d.save()

        logger.info(
            "Work '%s' saved for client '%s': %s",
            self.name,
            get_client_id(),
            await self.path(),
        )

    async def clear_data(self) -> None:
        """Clear all prescriptions from this work."""
        path = await self.path()
        await remove(path)
        await mkdir(path)

        self._data = []

        logger.info(
            "Removed all prescriptions from work '%s' for client '%s': %s",
            get_client_id(),
            self.name,
            path,
        )

    async def delete(self) -> None:
        """Remove the work from storage."""
        path = await self.path()
        await remove(path)

        logger.info(
            "Work '%s' removed for client '%s': %s", self.name, get_client_id(), path
        )

    async def archive(self) -> None:
        """Archive the work in the separate archive directory."""
        src_path = await self.path()
        dst_path = await get_archive_path() / self.name

        await copy(src_path, dst_path, exist_ok=True)

        logger.info(
            "Work '%s' archived for client '%s': %s",
            self.name,
            get_client_id(),
            dst_path,
        )

    @override
    def replace(self, **changes: object) -> Self:
        name = changes.get("name", self.name)
        data = changes.get("data", self.data)

        if not isinstance(name, str):
            raise TypeError(f"name must be a string, got {type(name)}")

        if not isinstance(data, list):
            raise TypeError(f"data must be a list, got {type(data)}")

        data = cast("list[object]", data)

        for i, d in enumerate(data):
            if not isinstance(d, Data):
                raise TypeError(
                    f"data must be a list[data], got {type(d)} for index {i}"
                )

        return type(self)(name=name, data=cast("list[Data]", data))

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

    @override
    def __len__(self) -> int:
        return len(self._data)

    @overload
    def __getitem__(self, index: int) -> Data: ...

    @overload
    def __getitem__(self, index: slice) -> list[Data]: ...

    @override
    def __getitem__(self, index: int | slice) -> Data | list[Data]:
        return self._data[index]

    @overload
    def __setitem__(self, index: int, value: Data) -> None: ...

    @overload
    def __setitem__(self, index: slice, value: Iterable[Data]) -> None: ...

    @override
    def __setitem__(self, index: int | slice, value: Data | Iterable[Data]) -> None:
        if isinstance(index, int):
            if isinstance(value, Data):
                self._data[index] = value
                return

            raise TypeError(f"value must be Data, got {type(value)}")

        self._data[index] = cast("Iterable[Data]", value)

    @override
    def __delitem__(self, index: int | slice) -> None:
        del self._data[index]

    @override
    def insert(self, index: int, value: Data) -> None:
        self._data.insert(index, value)

    @override
    def __iter__(self) -> Iterator[Data]:
        return iter(self._data)


async def _get_path(name: str) -> Path:
    if len(name.strip()) == 0:
        raise ValueError("Work name cannot be empty")

    return await get_storage_path() / name


async def get_data_path(name: str, *, data_name: str) -> Path:
    """Get the path of a data.

    :param name: Name of the work
    :param data_name: Name of the data
    :returns: Path
    """
    path = await _get_path(name) / data_name
    await mkdir(path, exist_ok=True)
    return path


async def has_data(name: str, *, data_name: str) -> bool:
    """Check if a data exists.

    :param name: Name of the work
    :param data_name: Name of the data
    :returns: Whether the data exists
    """
    return await exists(await get_data_path(name, data_name=data_name))


async def get_sample_path(name: str, *, data_name: str) -> Path:
    """Get the path of the sample file.

    :param name: Name of the work
    :param data_name: Name of the data
    :returns: Path
    """
    return await get_data_path(name, data_name=data_name) / _SAMPLE_FILE_NAME


async def get_data_file_path(name: str, *, data_name: str) -> Path:
    """Get the path of a data file.

    :param name: Name of the work
    :param data_name: Name of the data
    :returns: Path
    """
    return await get_data_path(name, data_name=data_name) / data_name


async def get_automation_progress_file_path(name: str, *, data_name: str) -> Path:
    """Get the path of the automation progress file.

    :param name: Name of the work
    :param data_name: Name of the data
    :returns: Path
    """
    return (
        await get_data_path(name, data_name=data_name) / _AUTOMATION_PROGRESS_FILE_NAME
    )


async def has(name: str) -> bool:
    """Check if a work exists.

    :param name: Name of the work
    :returns: Whether the work exists
    """
    return await exists(await _get_path(name))


async def _get_empty_data(name: str, *, image_path: Path) -> Data:
    data = image2pdf(await read_bytes(image_path))
    return Data(
        name=image_path.name,
        work_name=name,
        prescription_file=File(
            name=image_path.name,
            size=await size(image_path),
            type_=image_path.suffix,
            data=data,
        ),
        corrected_prescription_file=File(
            name=_SAMPLE_FILE_NAME, size=len(data), type_="application/pdf", data=data
        ),
    )


async def load(name: str) -> Work:
    """Load a work from storage.

    :param name: Name of the work
    :returns: Work
    :raises ValueError: If the work with the given name does not exist
    """
    path = await _get_path(name)
    if not await has(name):
        raise ValueError(f"Work '{name}' does not exist for client '{get_client_id()}'")

    data: list[Data] = []
    for d in sorted(
        await listdir(path),
        key=(
            lambda d: d.stat().st_birthtime
            if platform.get() == platform.OperatingSystem.WINDOWS
            else d.name
        ),
    ):
        if await is_empty(d) or await is_file(d):
            continue

        prescription_path = d / _PRESCRIPTION_FILE_NAME
        sample_path = d / _SAMPLE_FILE_NAME

        if not await exists(prescription_path) or not await exists(sample_path):
            logger.info(
                "Found corrupted data '%s' from work '%s' for client '%s': %s",
                d.name,
                name,
                get_client_id(),
                d,
            )

            data_file_path = await get_data_file_path(name, data_name=d.name)
            if await exists(data_file_path):
                await (await _get_empty_data(name, image_path=data_file_path)).save()
                logger.info(
                    "Saved empty data '%s' to work '%s' for client '%s': %s",
                    d.name,
                    name,
                    get_client_id(),
                    d,
                )
            else:
                await remove(d)
                logger.info(
                    "Removed corrupted data '%s' from work '%s' for client '%s': %s",
                    d.name,
                    name,
                    get_client_id(),
                    d,
                )
                continue

        try:
            data.append(
                Data(
                    **json.loads(
                        prescription_path.read_text(),
                    ),
                    prescription_file=File(
                        name=d.name,
                        data=d / d.name,
                        size=(d / d.name).stat().st_size,
                        type_=d.suffix,
                    ),
                    corrected_prescription_file=File(
                        name=_SAMPLE_FILE_NAME,
                        data=sample_path,
                        size=sample_path.stat().st_size,
                        type_="application/pdf",
                    ),
                    work_name=name,
                    name=d.name,
                )
            )
        except Exception:
            logger.exception("Failed to load data: %s", d.name)
            continue

    return Work(
        name,
        data=data,
    )


async def load_all() -> AsyncIterable[Work]:
    """Load all works from storage."""
    for work_dir in await listdir(await get_storage_path()):
        if await is_file(work_dir):
            continue

        try:
            yield await load(work_dir.name)
        except Exception:
            logger.exception("Failed to load work: %s", work_dir.name)
            continue


async def create(name: str) -> Work:
    """Create a new work.

    :param name: Name of the work
    :returns: The created work
    :raises ValueError: If the work with the given name already exists
    :raises ValueError: If the work name is empty
    """
    if await has(name):
        raise ValueError(f"Work '{name}' already exists for client '{get_client_id()}'")

    if len(name.strip()) == 0:
        raise ValueError("Work name cannot be empty")

    path = await _get_path(name)
    await mkdir(path, exist_ok=True)

    logger.info("Work '%s' created for client '%s': %s", name, get_client_id(), path)

    return Work(
        name,
        data=[],
    )


async def clear() -> None:
    """Clear all works from storage."""
    async for work in load_all():
        await work.delete()


async def create_mock_data(work_name: str, data_len: int) -> list[Data]:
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
                name=(await get_sample_path(work_name, data_name=str(i))).name,
                data=b"invalid",
                size=5,
                type_="application/pdf",
            ),
        )
        for i in range(data_len)
    ]
