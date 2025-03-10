"""Prescription API."""

import base64
import json
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from http import HTTPStatus
from typing import Any

import requests

from api import storage
from api.exceptions import PrescriptionError, RateLimitError
from components.inputs import File

from . import BASE_URL

URL = BASE_URL / "rxs_extractor/upload-prescription"
DEFAULT_DATE = datetime(year=1970, month=1, day=1, tzinfo=timezone.utc)
EXTRACTION_TIMEOUT = timedelta(minutes=1)


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Doctor:
    """Doctor data."""

    title: str = ""
    first_name: str = ""
    last_name: str = ""
    suffix: str = ""
    phone: str = ""
    fax: str = ""
    address: str = ""


@dataclass(frozen=True)
class Patient:
    """Patient data."""

    first_name: str = ""
    last_name: str = ""
    phone: str = ""
    gender: str = ""
    date_of_birth: datetime = DEFAULT_DATE
    phn: str = ""
    address: str = ""

    @property
    def full_name(self) -> str:
        """Patient full name."""
        return f"{self.first_name} {self.last_name}"


@dataclass(frozen=True)
class Medicine:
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


@dataclass(frozen=True)
class Prescription:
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


def is_available() -> bool:
    """Check if the service is available.

    :return: True if the service is available, False otherwise
    """
    try:
        response = requests.get(URL, timeout=1)
    except requests.exceptions.Timeout:
        return False

    return response.status_code == HTTPStatus.OK


def _parse_date(date: str) -> datetime:
    try:
        return datetime.strptime(date, "%d-%b-%Y").astimezone()
    except ValueError:
        return DEFAULT_DATE


IS_DEBUG = False

_MOCK_RESPONSE = {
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


def _create_prescription(
    name: str, json: dict[str, Any], prescription_file: File
) -> Prescription:
    doctor = json["Doctor-Details"]
    patient = json["Patient-Details"]
    medicines = json["Medicine-Details"]

    return Prescription(
        name=name,
        doctor=Doctor(
            title=doctor["Title"],
            first_name=doctor["First-Name"],
            last_name=doctor["Last-Name"],
            suffix=doctor["Suffix"],
            phone=doctor["Phone"],
            fax=doctor["Fax"],
            address=doctor["Address"],
        ),
        patient=Patient(
            first_name=patient["First-Name"],
            last_name=patient["Last-Name"],
            phone=patient["Phone"],
            gender=patient["Gender"],
            date_of_birth=_parse_date(patient["DOB"]),
            phn=patient["PHN"],
            address=patient["Address"],
        ),
        medicines=[
            Medicine(
                is_substitution_allowed=bool(medicine["SubstitutionAllowed"]),
                name=medicine["Name"],
                generic_name=medicine["GenericName"],
                brand_name=medicine["OriginalName"],
                strength=medicine["Strength"],
                form=medicine["Form"],
                is_special_case=bool(medicine["Special_Case"]),
                additional_action=medicine["Additional_Action"],
                sig_instruction=medicine["Sig-Instruction"],
                quantity=int(medicine["Quantity"] or 0),
                refills=int(medicine["Refills"] or 0),
                days=int(medicine["Days"] or 0),
                route=medicine["Route"],
                start_date=_parse_date(medicine["Start-Date"]),
                end_date=_parse_date(medicine["End-Date"]),
            )
            for medicine in medicines
        ],
        file=prescription_file,
        img2txt_score=json["Image2TextScore"],
    )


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

        return _create_prescription(
            name,
            _MOCK_RESPONSE,
            File(
                name=name,
                data=prescription_path,
                size=1,
                type="application/pdf",
            ),
        ), True

    if from_cache and extraction_path.exists():
        data = json.loads(extraction_path.read_text())
        pdf = prescription_path.read_bytes()

        return _create_prescription(
            name,
            data,
            File(
                name=prescription_path.name,
                size=len(pdf),
                type="application/pdf",
                data=prescription_path,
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

    storage.get_data_file_path(work_name, data_name=name).write_bytes(file.data)
    prescription_path.write_bytes(pdf)
    extraction_path.write_text(json.dumps(response_json, indent=4))

    try:
        return _create_prescription(
            name,
            response_json,
            File(
                name=prescription_path.name,
                size=len(pdf),
                type="application/pdf",
                data=prescription_path,
            ),
        ), False
    except KeyError as e:
        raise RuntimeError(
            f"Invalid JSON response from the server: {response.text}"
        ) from e


__all__ = [
    "Doctor",
    "Medicine",
    "Patient",
    "Prescription",
    "extract",
    "is_available",
]
