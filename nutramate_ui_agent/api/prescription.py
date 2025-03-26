"""Prescription API."""

import base64
import json
import logging
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from http import HTTPStatus
from pathlib import Path
from typing import TypedDict, TypeGuard, override

import dateutil.parser
import requests

from nutramate_ui_agent.api import storage
from nutramate_ui_agent.api.exceptions import PrescriptionError, RateLimitError
from nutramate_ui_agent.utils import File, JsonLike

from . import BASE_URL, USE_GPT

__all__ = [
    "Doctor",
    "Medicine",
    "Patient",
    "Prescription",
    "extract",
    "is_available",
]

URL = BASE_URL / "rxs_extractor/upload-prescription"

_DEFAULT_DATE = datetime(year=1970, month=1, day=1, tzinfo=UTC)
_EXTRACTION_TIMEOUT = timedelta(minutes=1)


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
class Doctor(JsonLike["Doctor", DoctorJson]):
    """Doctor data."""

    title: str = ""
    first_name: str = ""
    last_name: str = ""
    suffix: str = ""
    phone: str = ""
    fax: str = ""
    address: str = ""

    @override
    @staticmethod
    def from_json(json: DoctorJson | None, **kwargs: object) -> "Doctor":
        if json is None:
            return Doctor()

        return Doctor(
            title=json["Title"],
            first_name=json["First-Name"],
            last_name=json["Last-Name"],
            suffix=json["Suffix"],
            phone=json["Phone"],
            fax=json["Fax"],
            address=json["Address"],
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
class Patient(JsonLike["Patient", PatientJson]):
    """Patient data."""

    first_name: str = ""
    last_name: str = ""
    phone: str = ""
    gender: str = ""
    date_of_birth: datetime = _DEFAULT_DATE
    phn: str = ""
    address: str = ""

    @override
    @staticmethod
    def from_json(json: PatientJson | None, **kwargs: object) -> "Patient":
        if json is None:
            return Patient()

        return Patient(
            first_name=json["First-Name"],
            last_name=json["Last-Name"],
            phone=json["Phone"],
            gender=json["Gender"],
            date_of_birth=_parse_date(json["DOB"]),
            phn=json["PHN"],
            address=json["Address"],
            **kwargs,
        )

    @override
    def to_json(self) -> PatientJson:
        return {
            "First-Name": self.first_name,
            "Last-Name": self.last_name,
            "Phone": self.phone,
            "Gender": self.gender,
            "DOB": self.date_of_birth.strftime("%d-%b-%Y"),
            "PHN": self.phn,
            "Address": self.address,
        }


MedicineJson = TypedDict(
    "MedicineJson",
    {
        "DrugLine": str | None,
        "SubstitutionAllowed": bool,
        "Name": str,
        "GenericName": str,
        "OriginalName": str,
        "Strength": str,
        "Form": str,
        "Special_Case": bool,
        "Additional_Action": str,
        "Sig-Instruction": str,
        "Quantity": int,
        "Refills": int,
        "Days": int,
        "Route": str,
        "Start-Date": str,
        "End-Date": str,
    },
)


@dataclass(frozen=True)
class Medicine(JsonLike["Medicine", MedicineJson]):
    """Medicine data."""

    is_substitution_allowed: bool = False
    name: str = ""
    generic_name: str = ""
    brand_name: str = ""
    strength: str = ""
    form: str = ""
    is_special_case: bool = False
    additional_action: str = ""
    sig_instruction: str = ""
    quantity: int = 1
    refills: int = 0
    days: int = 1
    route: str = ""
    start_date: datetime = _DEFAULT_DATE
    end_date: datetime = _DEFAULT_DATE

    @override
    @staticmethod
    def from_json(json: MedicineJson | None, **kwargs: object) -> "Medicine":
        if json is None:
            return Medicine()

        return Medicine(
            is_substitution_allowed=bool(json["SubstitutionAllowed"]),
            name=json["Name"],
            generic_name=json["GenericName"],
            brand_name=json["OriginalName"],
            strength=json["Strength"],
            form=json["Form"],
            is_special_case=bool(json["Special_Case"]),
            additional_action=json["Additional_Action"],
            sig_instruction=json["Sig-Instruction"],
            quantity=int(json["Quantity"] or 1),
            refills=int(json["Refills"] or 0),
            days=int(json["Days"] or 1),
            route=json["Route"],
            start_date=_parse_date(json["Start-Date"]),
            end_date=_parse_date(json["End-Date"]),
            **kwargs,
        )

    @override
    def to_json(self) -> MedicineJson:
        return {
            "DrugLine": None,
            "SubstitutionAllowed": self.is_substitution_allowed,
            "Name": self.name,
            "GenericName": self.generic_name,
            "OriginalName": self.brand_name,
            "Strength": self.strength,
            "Form": self.form,
            "Special_Case": self.is_special_case,
            "Additional_Action": self.additional_action,
            "Sig-Instruction": self.sig_instruction,
            "Quantity": self.quantity,
            "Refills": self.refills,
            "Days": self.days,
            "Route": self.route,
            "Start-Date": self.start_date.isoformat(),
            "End-Date": self.end_date.isoformat(),
        }


PrescriptionJson = TypedDict(
    "PrescriptionJson",
    {
        "Doctor-Details": DoctorJson,
        "Patient-Details": PatientJson,
        "Medicine-Details": list[MedicineJson],
    },
)


@dataclass(frozen=True)
class Prescription(JsonLike["Prescription", PrescriptionJson]):
    """Prescription data."""

    doctor: Doctor
    patient: Patient
    medicines: list[Medicine]
    file: File
    corrected_file: File

    @property
    def name(self) -> str:
        """Get the name of the Prescription."""
        return self.file.name

    def to_data(self, *, work_name: str, **changes: object) -> storage.Data:
        """Convert Prescription to Data.

        :param work_name: The name of the work
        :param changes: The changes to replace in the Prescription data
        :return: The converted data instance
        """
        name = changes.pop("name", self.name)
        doctor = changes.pop("doctor", storage.Doctor(**asdict(self.doctor)))
        patient = changes.pop("patient", storage.Patient(**asdict(self.patient)))

        invalid_medicine_keys = {
            "is_substitution_allowed",
            "generic_name",
            "brand_name",
            "start_date",
            "end_date",
        }

        medicines = changes.pop(
            "medicines",
            [
                storage.Medicine(
                    **{
                        k: v
                        for k, v in asdict(m).items()
                        if k not in invalid_medicine_keys
                    },
                    is_seen=j == 0,
                )
                for j, m in enumerate(self.medicines)
            ],
        )
        prescription_file = changes.pop("prescription_file", self.file)
        corrected_prescription_file = changes.pop(
            "corrected_prescription_file", self.corrected_file
        )

        if not isinstance(name, str):
            raise TypeError(f"name must be a string, got {type(name)}")

        if not isinstance(doctor, storage.Doctor):
            raise TypeError(f"doctor must be Doctor, got {type(doctor)}")

        if not isinstance(patient, storage.Patient):
            raise TypeError(f"patient must be Patient, got {type(patient)}")

        if not isinstance(medicines, list):
            raise TypeError(f"medicines must be a list, got {type(medicines)}")

        if not isinstance(prescription_file, File):
            raise TypeError(
                f"prescription_file must be File, got {type(prescription_file)}"
            )

        if not isinstance(corrected_prescription_file, File):
            raise TypeError(
                "corrected_prescription_file must be File, got "
                f"{type(corrected_prescription_file)}"
            )

        return storage.Data(
            name=name,
            work_name=work_name,
            doctor=doctor,
            patient=patient,
            medicines=medicines,
            prescription_file=prescription_file,
            corrected_prescription_file=self.corrected_file,
            **changes,  # type: ignore[arg-type]
        )

    @override
    @staticmethod
    def from_json(json: PrescriptionJson | None, **kwargs: object) -> "Prescription":
        if json is None:
            raise ValueError("json cannot be None for class Prescription")

        file = kwargs.pop("file")
        corrected_file = kwargs.pop("corrected_file")

        if not isinstance(file, File):
            raise TypeError(f"file must be File, got {type(file)}")

        if not isinstance(corrected_file, File):
            raise TypeError(f"corrected_file must be File, got {type(corrected_file)}")

        if len(kwargs) > 0:
            raise ValueError(f"Unexpected keywords: {list(kwargs.keys())}")

        return Prescription(
            doctor=Doctor.from_json(json.get("Doctor-Details", None)),
            patient=Patient.from_json(json.get("Patient-Details", None)),
            medicines=[
                Medicine.from_json(medicine)
                for medicine in json.get("Medicine-Details", [])
            ],
            file=file,
            corrected_file=corrected_file,
        )

    @override
    def to_json(self) -> PrescriptionJson:
        return {
            "Doctor-Details": self.doctor.to_json(),
            "Patient-Details": self.patient.to_json(),
            "Medicine-Details": [medicine.to_json() for medicine in self.medicines],
        }


_SuccessResponse = TypedDict(
    "_SuccessResponse",
    {
        "AIAgent-Message": str,
        "PDF": str,
        "Image2TextScore": float,
    },
)


class SuccessResponse(_SuccessResponse, PrescriptionJson):
    pass


ErrorResponse = TypedDict(
    "ErrorResponse",
    {
        "error": str,
        "class": str,
        "function": str,
        "traceback": str,
    },
)


def _parse_date(date: str | datetime) -> datetime:
    if isinstance(date, datetime):
        return date

    if len(date.strip()) == 0:
        return _DEFAULT_DATE

    return dateutil.parser.parse(date).replace(tzinfo=UTC)


IS_DEBUG = False

_MOCK_PRESCRIPTION_JSON: PrescriptionJson = {
    "Doctor-Details": {
        "Title": "Dr.",
        "First-Name": "John",
        "Last-Name": "Doe",
        "Suffix": "",
        "Phone": "123-456-7890",
        "Fax": "123-456-7890",
        "Address": "123 Main St, Anytown, Canada",
    },
    "Patient-Details": {
        "First-Name": "Jane",
        "Last-Name": "Smith",
        "Phone": "987-654-3210",
        "Gender": "Female",
        "DOB": "24-Aug-1988",
        "PHN": "123-456-7890",
        "Address": "123 Main St, Anytown, Canada",
    },
    "Medicine-Details": [
        {
            "DrugLine": None,
            "SubstitutionAllowed": True,
            "Name": "Ibuprofen",
            "GenericName": "Ibuprofen",
            "OriginalName": "Advil",
            "Strength": "325mg",
            "Form": "Tablet",
            "Special_Case": False,
            "Additional_Action": "",
            "Sig-Instruction": "Take 2 tablets daily",
            "Quantity": 2,
            "Refills": 3,
            "Days": 30,
            "Route": "Oral",
            "Start-Date": "01-JAN-2022",
            "End-Date": "01-JAN-2022",
        },
        {
            "DrugLine": None,
            "SubstitutionAllowed": False,
            "Name": "Tylenol",
            "GenericName": "Tylenol",
            "OriginalName": "Tylenol",
            "Strength": "325mg",
            "Form": "Tablet",
            "Special_Case": False,
            "Additional_Action": "",
            "Sig-Instruction": "Take 2 tablets daily",
            "Quantity": 2,
            "Refills": 3,
            "Days": 30,
            "Route": "Oral",
            "Start-Date": "01-JAN-2022",
            "End-Date": "01-JAN-2022",
        },
    ],
}


def _get_extraction_path(name: str, *, data_name: str) -> Path:
    return storage.get_data_path(name, data_name=data_name) / "extraction.json"


def _save(
    file: File, response: PrescriptionJson, sample: bytes, work_name: str
) -> None:
    path = storage.get_data_file_path(work_name, data_name=file.name)
    path.write_bytes(file.data)
    logger.info("Saved %s to %s", file.name, path)

    path = storage.get_sample_path(work_name, data_name=file.name)
    path.write_bytes(sample)
    logger.info("Saved sample to %s", path)

    path = _get_extraction_path(work_name, data_name=file.name)
    path.write_text(json.dumps(response, indent=4))
    logger.info("Saved extraction to %s", path)


def _raise_for_status(response: requests.Response) -> None:
    if response.status_code == HTTPStatus.TOO_MANY_REQUESTS:
        raise RateLimitError("Rate limit exceeded.")

    if response.status_code not in (HTTPStatus.OK, HTTPStatus.CREATED):
        raise RuntimeError(response.text)


def _get_name(work_name: str, file: File) -> str:
    name = file.name
    suffix = 1
    while storage.has_data(work_name, data_name=name):
        parts = name.rsplit(".", 1)
        if len(parts) == 1:
            file_name, ext = parts[0], ""
        else:
            file_name, ext = parts

        name = f"{file_name.rsplit('_', 1)[0]}_{suffix}.{ext}".rstrip(".")
        suffix += 1

    return name


def is_available() -> bool:
    """Check if the service is available.

    :return: True if the service is available, False otherwise
    """
    try:
        response = requests.get(URL, timeout=1)
    except requests.exceptions.Timeout:
        return False

    return response.status_code == HTTPStatus.OK


def _is_success_json(json: object) -> TypeGuard[SuccessResponse]:
    if not isinstance(json, dict):
        return False

    return all(key in SuccessResponse.__annotations__ for key in json)


def _is_error_json(json: object) -> TypeGuard[ErrorResponse]:
    if not isinstance(json, dict):
        return False

    return all(key in ErrorResponse.__annotations__ for key in json)


def extract(
    file: File, *, work_name: str, from_cache: bool = True
) -> tuple[Prescription, bool]:
    """Extract the prescription from the pdf.

    :param file: The file object to extract a prescription from
    :param work_name: The name of the work
    :param from_cache: Whether to load from cache if present
    :returns: Extracted prescription, and whether it was loaded from cache or not
    :raises PrescriptionError: If the prescription could not be extracted
    """
    # ruff: noqa: ERA001

    name = _get_name(work_name, file)
    file = file.replace(name=name)

    sample_path = storage.get_sample_path(work_name, data_name=name)

    if IS_DEBUG:
        _save(file, _MOCK_PRESCRIPTION_JSON, base64.b64decode("invalid"), work_name)

        return Prescription.from_json(
            _MOCK_PRESCRIPTION_JSON,
            name=name,
            file=file,
            corrected_file=File(
                name=name,
                data=sample_path,
                size=1,
                type_="application/pdf",
            ),
        ), True

    if from_cache and _get_extraction_path(work_name, data_name=name).exists():
        data = json.loads(_get_extraction_path(work_name, data_name=name).read_text())
        pdf = sample_path.read_bytes()

        return Prescription.from_json(
            data,
            name=name,
            file=file,
            corrected_file=File(
                name=sample_path.name,
                data=sample_path,
                size=1,
                type_="application/pdf",
            ),
        ), True

    if not is_available():
        raise PrescriptionError("Server is temporarily not available.")

    logger.info("Sending file to the server for extraction: %s", file.name)

    response = requests.post(
        URL,
        data={
            "use_gpt": USE_GPT,
        },
        files={
            "prescription_file": (
                file.name,
                file.data,
                file.type,
            )
        },
        timeout=_EXTRACTION_TIMEOUT.total_seconds(),
    )

    _raise_for_status(response)
    response_json = response.json()

    if _is_error_json(response_json):
        raise RuntimeError(response_json["error"])

    if not _is_success_json(response_json):
        raise RuntimeError(f"Unexpected JSON response from the server: {response_json}")

    logger.info("AIAgent-Message: %s", response_json["AIAgent-Message"])

    try:
        pdf = base64.b64decode(response_json["PDF"])
        response_json["PDF"] = ""

        prescription = Prescription.from_json(
            response_json,
            file=file.replace(
                data=storage.get_data_file_path(work_name, data_name=name)
            ),
            corrected_file=File(
                name=sample_path.name,
                size=len(pdf),
                data=sample_path,
                type_="application/pdf",
            ),
        )
    except Exception as e:
        raise RuntimeError(
            f"Unexpected JSON response from the server: {response_json}"
        ) from e
    else:
        _save(file, response_json, pdf, work_name)

    return prescription, False
