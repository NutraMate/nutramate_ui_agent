"""Prescription API."""

import json
import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from http import HTTPStatus
from pathlib import Path
from typing import Any

import requests

from api.exceptions import PrescriptionError, RateLimitError
from components.inputs import File
from utils import STORAGE_DIR

from . import BASE_URL

URL = BASE_URL / "rxs_extractor/upload-prescription"
DEFAULT_DATE = datetime(year=1970, month=1, day=1, tzinfo=UTC)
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
    quantity: int = 0
    refills: int = 0
    days: int = 0
    route: str = ""
    start_date: datetime = DEFAULT_DATE
    end_date: datetime = DEFAULT_DATE


@dataclass(frozen=True)
class Prescription:
    """Prescription data."""

    doctor: Doctor
    patient: Patient
    medicines: list[Medicine]
    file: str
    """Base64 encoded prescription file."""

    img2txt_score: float
    storage_path: Path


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
        return datetime.strptime(date, "%d-%b-%Y").replace(tzinfo=UTC)
    except ValueError:
        return DEFAULT_DATE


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
            "DBBrandName": "Advil",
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
            "DBBrandName": "Tylenol",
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
    "PDF": "base64 string",
    "Image2TextScore": 90,
}


def _json2prescription(json: dict[str, Any], storage_path: Path) -> Prescription:
    doctor = json["Doctor-Details"]
    patient = json["Patient-Details"]
    medicines = json["Medicine-Details"]

    return Prescription(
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
                is_substitution_allowed=medicine["SubstitutionAllowed"],
                name=medicine["Name"],
                generic_name=medicine["GenericName"],
                brand_name=medicine["DBBrandName"],
                strength=medicine["Strength"],
                form=medicine["Form"],
                is_special_case=medicine["Special_Case"],
                additional_action=medicine["Additional_Action"],
                sig_instruction=medicine["Sig-Instruction"],
                quantity=medicine["Quantity"],
                refills=medicine["Refills"],
                days=medicine["Days"],
                route=medicine["Route"],
                start_date=_parse_date(medicine["Start-Date"]),
                end_date=_parse_date(medicine["End-Date"]),
            )
            for medicine in medicines
        ],
        file=json["PDF"],
        img2txt_score=json["Image2TextScore"],
        storage_path=storage_path,
    )


def extract(file: File) -> Prescription:
    """Extract the prescription from the pdf.

    :param data: Bytes or base64 encoded string
    :returns: Extracted prescription
    :raises PrescriptionError: If the prescription could not be extracted
    """
    # ruff: noqa: ERA001

    # return _json2prescription(
    #     _MOCK_RESPONSE,
    #     STORAGE_DIR / datetime.now().astimezone().isoformat(),
    # )

    if not is_available():
        raise PrescriptionError("Prescription extraction server is not available")

    try:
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
    except Exception as e:
        raise PrescriptionError("Error from sending request to extraction server") from e

    if response.status_code == HTTPStatus.TOO_MANY_REQUESTS:
        raise RateLimitError("Rate limit exceeded")

    if response.status_code not in {HTTPStatus.OK, HTTPStatus.CREATED}:
        raise PrescriptionError(response.text)

    try:
        response_json = response.json()
    except requests.exceptions.JSONDecodeError as e:
        raise PrescriptionError(
            f"Invalid JSON response from the server: {response.text}"
        ) from e

    if not isinstance(response_json, dict):
        raise PrescriptionError(
            f"Invalid JSON response from the server: {response.text}"
        )

    if "error" in response_json:
        raise PrescriptionError(response_json["error"])

    storage_path = STORAGE_DIR / datetime.now().astimezone().isoformat()

    try:
        prescription = _json2prescription(response_json, storage_path)
    except Exception as e:
        raise PrescriptionError(
            "Unexpected JSON structure from the server response"
        ) from e

    try:
        storage_path.mkdir(parents=True, exist_ok=True)

        with (storage_path / file.name).open("wb") as f:
            f.write(file.data)

        response_json.pop("PDF", None)

        with (storage_path / "extraction.json").open("w") as f:
            json.dump(response_json, f, indent=4)

    except Exception as e:
        raise PrescriptionError("Failed to store the extracted prescription") from e

    return prescription


__all__ = [
    "Doctor",
    "Medicine",
    "Patient",
    "Prescription",
    "extract",
    "is_available",
]
