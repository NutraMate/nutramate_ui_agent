"""Storage API."""

import json
import logging
import shutil
from collections.abc import Iterable, Iterator, MutableSequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import (
    Literal,
    Self,
    TypedDict,
    cast,
    get_args,
    overload,
    override,
)

import dateutil.parser
import yaml

from nutramate_ui_agent.utils import (
    ROOT_DIR,
    File,
    JsonLike,
    Replaceable,
    RequiredMixin,
    is_testing,
)

__all__ = [
    "Data",
    "Doctor",
    "Medicine",
    "Patient",
    "Work",
    "get_inbound_storage_path",
    "get_storage_path",
]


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


_SAMPLE_FILE_NAME = "sample.pdf"
_PRESCRIPTION_FILE_NAME = "prescription.json"
_AUTOMATION_PROGRESS_FILE_NAME = "automation_flow_config.yml"

_DEFAULT_DATE = datetime(year=1970, month=1, day=1, tzinfo=UTC)


logger = logging.getLogger(__name__)


DoctorJson = TypedDict(
    "DoctorJson",
    {
        "Title": str,
        "First-Name": str,
        "Last-Name": str,
        "Suffix": str,
        "Phone": str,
        "Fax": str,
        "Address": str,
    },
)


@dataclass(frozen=True)
class Doctor(RequiredMixin, JsonLike["Doctor", DoctorJson], Replaceable):
    """Doctor for Kroll."""

    title: str = ""
    first_name: str = ""
    last_name: str = ""
    suffix: str = ""
    phone: str = ""
    fax: str = ""
    address: str = ""

    @override
    def required_fields(self) -> list[str]:
        return ["first_name", "last_name"]
        # return ["first_name", "last_name", "phone"]  # noqa: ERA001

    @override
    @staticmethod
    def from_json(json: DoctorJson | None, **kwargs: object) -> "Doctor":
        if json is None:
            return Doctor()

        return Doctor(
            title=json.get("Title", Doctor.title),
            first_name=json.get("First-Name", Doctor.first_name),
            last_name=json.get("Last-Name", Doctor.last_name),
            suffix=json.get("Suffix", Doctor.suffix),
            phone=json.get("Phone", Doctor.phone),
            fax=json.get("Fax", Doctor.fax),
            address=json.get("Address", Doctor.address),
            **kwargs,
        )

    @override
    def to_json(self) -> DoctorJson:
        return {
            "Title": self.title,
            "First-Name": self.first_name,
            "Last-Name": self.last_name,
            "Suffix": self.suffix,
            "Phone": self.phone,
            "Fax": self.fax,
            "Address": self.address,
        }


PatientJson = TypedDict(
    "PatientJson",
    {
        "First-Name": str,
        "Last-Name": str,
        "Phone": str,
        "Gender": str,
        "DOB": str,
        "PHN": str,
        "Address": str,
    },
)


@dataclass(frozen=True)
class Patient(RequiredMixin, JsonLike["Patient", PatientJson], Replaceable):
    """Patient for Kroll."""

    first_name: str = ""
    last_name: str = ""
    phone: str = ""
    gender: str = ""
    date_of_birth: datetime = _DEFAULT_DATE
    phn: str = ""
    address: str = ""

    _DATETIME_FORMAT = "%d/%m/%Y"

    @property
    def full_name(self) -> str:
        """Patient full name."""
        return f"{self.first_name} {self.last_name}".strip()

    @override
    def required_fields(self) -> list[str]:
        return ["first_name", "last_name", "phn"]

    @override
    @staticmethod
    def from_json(json: PatientJson | None, **kwargs: object) -> "Patient":
        if json is None:
            return Patient()

        try:
            date_of_birth = dateutil.parser.parse(
                json.get("DOB", str(Patient.date_of_birth))
            )
        except ValueError:
            date_of_birth = Patient.date_of_birth

        return Patient(
            first_name=json.get("First-Name", Patient.first_name),
            last_name=json.get("Last-Name", Patient.last_name),
            phone=json.get("Phone", Patient.phone),
            gender=json.get("Gender", Patient.gender),
            date_of_birth=date_of_birth,
            phn=json.get("PHN", Patient.phn),
            address=json.get("Address", Patient.address),
            **kwargs,
        )

    @override
    def to_json(self) -> PatientJson:
        return {
            "First-Name": self.first_name,
            "Last-Name": self.last_name,
            "Phone": self.phone,
            "Gender": self.gender,
            "DOB": self.date_of_birth.strftime(self._DATETIME_FORMAT),
            "PHN": self.phn,
            "Address": self.address,
        }


MedicineNameType = Literal[
    "Brand",
    "Generic",
]

MedicineStatus = Literal[
    "Fill",
    "Unfill",
    "Not Disp",
    "Stock Trans",
]

MedicineJson = TypedDict(
    "MedicineJson",
    {
        "Name": str,
        "NameType": MedicineNameType,
        "BrandName": str,
        "GenericName": str | None,
        "Strength": str,
        "Form": str,
        "Sig-Instruction": str,
        "Quantity": str,
        "Refills": str,
        "Days": str,
        "Route": str,
        "Special_Case": bool,
        "Additional_Action": str,
        "Disp_In_Pack_Size": bool,
        "Rx-Status": MedicineStatus,
        "Seen": bool,
    },
)


@dataclass(frozen=True)
class Medicine(RequiredMixin, JsonLike["Medicine", MedicineJson], Replaceable):
    """Medicine for Kroll."""

    brand_name: str = ""
    generic_name: str | None = None
    name_type: MedicineNameType = get_args(MedicineNameType)[0]

    strength: str = ""
    form: str = ""
    sig_instruction: str = ""
    quantity: int = 1
    refills: int = 0
    days: int = 1
    route: str = ""
    is_special_case: bool = False
    additional_action: str = ""
    dispense_in_pack_size: bool = False
    status: MedicineStatus = get_args(MedicineStatus)[0]

    is_seen: bool = False
    is_deleted: bool = False

    @property
    def has_generic_name(self) -> bool:
        """Check if the medicine has a generic name."""
        return self.generic_name is not None

    @property
    def name(self) -> str:
        """Medicine name."""
        return (
            self.brand_name
            if self.name_type == "Brand" or self.generic_name is None
            else self.generic_name
        )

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

    @override
    @staticmethod
    def from_json(json: MedicineJson | None, **kwargs: object) -> "Medicine":
        if json is None:
            return Medicine()

        if len(kwargs) > 0:
            raise ValueError(f"Unexpected keywords: {list(kwargs.keys())}")

        brand_name = json.get("BrandName", Medicine.brand_name)
        generic_name = json.get("GenericName", Medicine.generic_name)

        return Medicine(
            name_type=json.get("NameType", "Generic" if generic_name else "Brand"),
            brand_name=brand_name,
            generic_name=generic_name,
            strength=json.get("Strength", Medicine.strength),
            form=json.get("Form", Medicine.form),
            sig_instruction=json.get("Sig-Instruction", Medicine.sig_instruction),
            quantity=int(json.get("Quantity", Medicine.quantity)),
            refills=int(json.get("Refills", Medicine.refills)),
            days=int(json.get("Days", Medicine.days)),
            route=json.get("Route", Medicine.route),
            is_special_case=bool(json.get("Special_Case", Medicine.is_special_case)),
            additional_action=json.get("Additional_Action", Medicine.additional_action),
            dispense_in_pack_size=bool(
                json.get("Disp_In_Pack_Size", Medicine.dispense_in_pack_size)
            ),
            status=json.get("Rx-Status", Medicine.status),
            is_seen=bool(json.get("Seen", Medicine.is_seen)),
        )

    @override
    def to_json(self) -> MedicineJson:
        return {
            "Name": self.name,
            "NameType": self.name_type,
            "BrandName": self.brand_name,
            "GenericName": self.generic_name,
            "Strength": self.strength,
            "Form": self.form,
            "Sig-Instruction": self.sig_instruction,
            "Quantity": str(self.quantity),
            "Refills": str(self.refills),
            "Days": str(self.days),
            "Route": self.route,
            "Special_Case": self.is_special_case,
            "Additional_Action": self.additional_action,
            "Disp_In_Pack_Size": self.dispense_in_pack_size,
            "Rx-Status": self.status,
            "Seen": self.is_seen,
        }

    @override
    def replace(self, **changes: object) -> Self:
        name = changes.pop("name", None)
        if name is not None:
            changes["brand_name" if self.name_type == "Brand" else "generic_name"] = (
                name
            )

        return super().replace(**changes)


AdjudicationDecision = Literal[
    "Ignore", "Fill Later", "Fill Now", "Finalize Work Order"
]

DataJson = TypedDict(
    "DataJson",
    {
        "Doctor-Details": DoctorJson,
        "Patient-Details": PatientJson,
        "Medicine-Details": list[MedicineJson],
        "Prescription-Date": str,
        "Adjudication-Decision": AdjudicationDecision,
        "Image-Path": str,
        "Seen": bool,
    },
)


@dataclass(frozen=True)
class Data(RequiredMixin, JsonLike["Data", DataJson], Replaceable):
    """Storage data."""

    name: str | None = None
    work_name: str | None = None

    doctor: Doctor = field(default_factory=Doctor)
    patient: Patient = field(default_factory=Patient)
    medicines: list[Medicine] = field(default_factory=list)
    prescription_date: datetime = field(default_factory=datetime.now)
    adjudication_decision: AdjudicationDecision = get_args(AdjudicationDecision)[0]
    prescription_file: File = field(default_factory=File)
    corrected_prescription_file: File = field(default_factory=File)

    is_seen: bool = False
    start_over: bool = True
    medicine_index: int = 0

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

        return _get_path(self.work_name) / self.name

    @property
    def updated_at(self) -> datetime:
        """Get the updated at of the data."""
        return datetime.fromtimestamp(
            (self.path / _PRESCRIPTION_FILE_NAME).stat().st_mtime
        ).astimezone()

    @property
    def exists(self) -> bool:
        """Check if the data exists in the storage."""
        if self.name is None or self.work_name is None:
            return False

        return self.path.exists()

    @property
    def is_sent(self) -> bool:
        """Check if the data is sent to Kroll. Returns True even if it failed.
        To check if it was successful, use `is_sent_successfully`.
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
            self.doctor.required_fields() + self.patient.required_fields() + []
            if len(self.medicines) == 0
            else self.medicines[0].required_fields()
        )

    @override
    def are_required_filled(self) -> bool:
        """Check if all required fields are filled.

        :return: True if all required fields are filled, False otherwise
        """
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

    @override
    @staticmethod
    def from_json(json: DataJson | None, **kwargs: object) -> "Data":
        if json is None:
            return Data()

        return Data(
            doctor=Doctor.from_json(json.get("Doctor-Details", None)),
            patient=Patient.from_json(json.get("Patient-Details", None)),
            medicines=[Medicine.from_json(m) for m in json.get("Medicine-Details", [])],
            adjudication_decision=json.get(
                "Adjudication-Decision", Data.adjudication_decision
            ),
            is_seen=json.get("Seen", Data.is_seen),
            **kwargs,  # type: ignore[arg-type]
        )

    @override
    def to_json(self) -> DataJson:
        return {
            "Doctor-Details": self.doctor.to_json(),
            "Patient-Details": self.patient.to_json(),
            "Medicine-Details": [
                m.to_json() for m in self.medicines if not m.is_deleted
            ],
            "Prescription-Date": self.prescription_date.strftime("%Y-%m-%d"),
            "Adjudication-Decision": self.adjudication_decision,
            "Image-Path": str(
                (self.path / self.corrected_prescription_file.name).absolute()
            ),
            "Seen": self.is_seen,
        }

    def save(self) -> None:
        """Save data to work."""
        self.path.mkdir(parents=True, exist_ok=True)

        (self.path / _PRESCRIPTION_FILE_NAME).write_text(
            json.dumps(
                self.to_json(),
                indent=4,
            )
        )

        if self.prescription_file.size > 0:
            (self.path / self.prescription_file.name).write_bytes(
                self.prescription_file.data
            )

        if self.corrected_prescription_file.size > 0:
            (self.path / self.corrected_prescription_file.name).write_bytes(
                self.corrected_prescription_file.data
            )

        logger.info("Data %s saved: %s", self.title, self.path)

    def delete(self) -> None:
        """Delete data from work."""
        shutil.rmtree(self.path)
        logger.info("Data %s deleted: %s", self.title, self.path)


class Work(Replaceable, MutableSequence[Data]):
    """Work data."""

    _path: Path | None
    _data: list[Data]

    @override
    def __init__(
        self,
        name: str,
        *,
        data: Iterable[Data],
    ) -> None:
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

    def append(self, data: Data) -> None:
        """Append a data to the work.

        :param data: The data to append.
        """
        self._data.append(data)

    def save(self) -> None:
        """Save the work to storage."""
        if len(self) == 0:
            return

        for d in self.data:
            d.save()

        logger.info("Work %s saved: %s", self.name, self._path)

    def clear_data(self) -> None:
        """Clear all prescriptions from this work."""
        for d in self.path.iterdir():
            shutil.rmtree(d)

        self._data = []

        logger.info("Removed all prescriptions from work %s: %s", self.name, self._path)

    def delete(self) -> None:
        """Remove the work from storage."""
        shutil.rmtree(self.path)

        logger.info("Work %s removed: %s", self.name, self._path)

    @override
    def replace(self, **changes: object) -> Self:
        name = changes.get("name") or self.name
        data = changes.get("data", self.data)

        if not isinstance(name, str):
            raise TypeError(f"name must be a string, got {type(name)}")

        if not isinstance(data, list):
            raise TypeError(f"data must be a list, got {type(data)}")

        return type(self)(name=name, data=data)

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
    def __getitem__(self, index: int) -> Data:
        return self._data[index]

    @overload
    def __getitem__(self, index: slice) -> list[Data]:
        return self._data[index]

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

        if isinstance(value, Iterable):
            self._data[index] = value
            return

        raise TypeError(f"value must be Iterable, got {type(value)}")

    @override
    def __delitem__(self, index: int | slice) -> None:
        del self._data[index]

    @override
    def insert(self, index: int, value: Data) -> None:
        self._data.insert(index, value)

    @override
    def __iter__(self) -> Iterator[Data]:
        return iter(self._data)


def _is_empty(path: Path) -> bool:
    return not any(path.glob("*"))


def _get_path(name: str) -> Path:
    if len(name.strip()) == 0:
        raise ValueError("Work name cannot be empty")

    return get_storage_path() / name


def get_data_path(name: str, *, data_name: str) -> Path:
    """Get the path of a data.

    :param name: Name of the work
    :param data_name: Name of the data
    :returns: Path
    """
    path = _get_path(name) / data_name
    path.mkdir(parents=True, exist_ok=True)
    return path


def has_data(name: str, *, data_name: str) -> bool:
    """Check if a data exists.

    :param name: Name of the work
    :param data_name: Name of the data
    :returns: Whether the data exists
    """
    return (get_data_path(name, data_name=data_name) / data_name).exists()


def get_sample_path(name: str, *, data_name: str) -> Path:
    return get_data_path(name, data_name=data_name) / _SAMPLE_FILE_NAME


def get_data_file_path(name: str, *, data_name: str) -> Path:
    """Get the path of a data file.

    :param name: Name of the work
    :param data_name: Name of the data
    :returns: Path
    """
    return get_data_path(name, data_name=data_name) / data_name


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


def load(name: str) -> Work:
    """Load a work from storage.

    :param name: Name of the work
    :returns: Work
    :raises ValueError: If the work with the given name does not exist
    """
    path = _get_path(name)
    if not has(name):
        raise ValueError(f"Work {name} does not exist")

    data = []
    for d in path.iterdir():
        if _is_empty(d) or d.is_file():
            continue

        prescription_path = d / _PRESCRIPTION_FILE_NAME
        sample_path = d / _SAMPLE_FILE_NAME

        if not prescription_path.exists() or not sample_path.exists():
            shutil.rmtree(d)
            logger.info(
                "Removed corrupted data '%s' from work '%s': %s", d.name, name, d
            )
            continue

        try:
            data.append(
                Data.from_json(
                    json.loads(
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


def load_all() -> Iterable[Work]:
    """Load all works from storage."""
    for work_dir in get_storage_path().iterdir():
        if work_dir.is_file():
            continue

        try:
            yield load(work_dir.name)
        except Exception:
            logger.exception("Failed to load work: %s", work_dir.name)
            continue


def create(name: str) -> Work:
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

    return Work(
        name,
        data=[],
    )


def clear() -> None:
    """Clear all works from storage."""
    for work in load_all():
        work.delete()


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
