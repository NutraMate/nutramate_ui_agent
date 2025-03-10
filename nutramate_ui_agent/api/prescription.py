"""Prescription API."""

import base64
import json
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from http import HTTPStatus
from typing import Any, Self, TypedDict, override

import dateutil.parser
import requests
from nutramate_ui_agent.utils import JsonLike

from api import storage
from api.exceptions import PrescriptionError, RateLimitError
from components.inputs import File

from . import BASE_URL

URL = BASE_URL / "rxs_extractor/upload-prescription"
DEFAULT_DATE = datetime(year=1970, month=1, day=1).astimezone()
EXTRACTION_TIMEOUT = timedelta(minutes=1)


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Doctor(JsonLike):
    """Doctor data."""

    title: str = ""
    first_name: str = ""
    last_name: str = ""
    suffix: str = ""
    phone: str = ""
    fax: str = ""
    address: str = ""

    Json = TypedDict(
        "Json",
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

    @override
    @staticmethod
    def from_json(json: Json, **kwargs: dict[str, Any]) -> Self:
        if len(json) == 0:
            raise ValueError("Json is empty")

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
    def to_json(self) -> Json:
        return {
            "Title": self.title,
            "First-Name": self.first_name,
            "Last-Name": self.last_name,
            "Suffix": self.suffix,
            "Phone": self.phone,
            "Fax": self.fax,
            "Address": self.address,
        }


@dataclass(frozen=True)
class Patient(JsonLike):
    """Patient data."""

    first_name: str = ""
    last_name: str = ""
    phone: str = ""
    gender: str = ""
    date_of_birth: datetime = DEFAULT_DATE
    phn: str = ""
    address: str = ""

    Json = TypedDict(
        "Json",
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

    @property
    def full_name(self) -> str:
        """Patient full name."""
        return f"{self.first_name} {self.last_name}"

    @override
    @staticmethod
    def from_json(json: Json, **kwargs: dict[str, Any]) -> Self:
        if len(json) == 0:
            raise ValueError("Json is empty")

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


@dataclass(frozen=True)
class Medicine(JsonLike):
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
    start_date: datetime = DEFAULT_DATE
    end_date: datetime = DEFAULT_DATE

    Json = TypedDict(
        "Json",
        {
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

    @override
    @staticmethod
    def from_json(json: Json, **kwargs: dict[str, Any]) -> Self:
        if len(json) == 0:
            raise ValueError("Json is empty")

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
    def to_json(self) -> Json:
        return {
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


@dataclass(frozen=True)
class Prescription(JsonLike):
    """Prescription data."""

    name: str

    doctor: Doctor
    patient: Patient
    medicines: list[Medicine]
    file: File
    img2txt_score: float

    @property
    def title(self) -> str:
        """Get the title of the prescription."""
        return self.patient.full_name or self.file.name

    Json = TypedDict(
        "Json",
        {
            "Name": str,
            "Doctor-Details": Doctor.Json,
            "Patient-Details": Patient.Json,
            "Medicine-Details": list[Medicine.Json],
            "PDF": str,
            "Image2TextScore": float,
        },
    )

    @override
    @staticmethod
    def from_json(json: Json, **kwargs: dict[str, Any]) -> Self:
        return Prescription(
            doctor=Doctor.from_json(json["Doctor-Details"]),
            patient=Patient.from_json(json["Patient-Details"]),
            medicines=[
                Medicine.from_json(medicine) for medicine in json["Medicine-Details"]
            ],
            img2txt_score=json["Img2Txt-Score"],
            **kwargs,
        )


def is_available() -> bool:
    """Check if the service is available.

    :return: True if the service is available, False otherwise
    """
    try:
        response = requests.get(URL, timeout=1)
    except requests.exceptions.Timeout:
        return False

    return response.status_code == HTTPStatus.OK


def _parse_date(date: str | datetime) -> datetime:
    if isinstance(date, datetime):
        return date

    if len(date.strip()) == 0:
        return DEFAULT_DATE

    return dateutil.parser.parse(date).astimezone()


IS_DEBUG = False

_MOCK_RESPONSE: Prescription.Json = {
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
    "PDF": "",
    "Image2TextScore": 90,
}


def extract(
    file: File, *, work_name: str, from_cache: bool = True
) -> tuple[Prescription, bool]:
    """Extract the prescription from the pdf.

    :param data: Bytes or base64 encoded string
    :param from_cache: Whether to load from cache if present
    :returns: Extracted prescription, and whether it was loaded from cache or not
    :raises PrescriptionError: If the prescription could not be extracted
    """
    # ruff: noqa: ERA001

    name = file.name

    storage_path = storage.get_data_path(work_name, data_name=name)
    extraction_path = storage_path / "extraction.json"
    prescription_path = storage.get_sample_path(work_name, data_name=name)

    if IS_DEBUG:
        pdf = base64.b64decode(_MOCK_RESPONSE["PDF"])

        storage.get_data_file_path(work_name, data_name=name).write_bytes(file.data)
        prescription_path.write_bytes(pdf)
        extraction_path.write_text(json.dumps(_MOCK_RESPONSE, indent=4))

        return Prescription.from_json(
            _MOCK_RESPONSE,
            name=name,
            file=File(
                name=name,
                data=prescription_path,
                size=1,
                type="application/pdf",
            ),
        ), True

    if from_cache and extraction_path.exists():
        data = json.loads(extraction_path.read_text())
        pdf = prescription_path.read_bytes()

        return Prescription.from_json(
            data,
            name=name,
            file=File(
                name=name,
                data=prescription_path,
                size=1,
                type="application/pdf",
            ),
        ), True

    if not is_available():
        raise PrescriptionError("Server is temporarily not available.")

    response = requests.post(
        URL,
        files={
            "prescription_file": (
                file.name,
                file.data,
                file.type,
            )
        },
        timeout=EXTRACTION_TIMEOUT.total_seconds(),
    )

    if response.status_code == HTTPStatus.TOO_MANY_REQUESTS:
        raise RateLimitError("Rate limit exceeded.")

    if response.status_code not in {HTTPStatus.OK, HTTPStatus.CREATED}:
        raise RuntimeError(response.text)

    response_json = response.json()

    if not isinstance(response_json, dict):
        raise TypeError(f"Invalid JSON response from the server: {response.text}")

    if "error" in response_json:
        raise RuntimeError(response_json["error"])

    pdf = base64.b64decode(response_json.pop("PDF"))

    try:
        prescription = Prescription.from_json(
            response_json,
            name=name,
            file=File(
                name=name,
                size=len(pdf),
                data=prescription_path,
                type="application/pdf",
            ),
        )
    except ValueError as e:
        raise PrescriptionError(
            response_json.get("AIAgent-Message", "Unknown Reason")
        ) from e
    except KeyError as e:
        raise RuntimeError(
            f"Invalid JSON response from the server: {response.text}"
        ) from e
    else:
        storage.get_data_file_path(work_name, data_name=name).write_bytes(file.data)
        prescription_path.write_bytes(pdf)
        extraction_path.write_text(json.dumps(response_json, indent=4))

    return prescription, False


__all__ = [
    "Doctor",
    "Medicine",
    "Patient",
    "Prescription",
    "extract",
    "is_available",
]
