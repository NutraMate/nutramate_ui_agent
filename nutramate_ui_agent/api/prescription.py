"""Prescription API."""

import base64
import io
import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from http import HTTPStatus

import requests

from api.exceptions import PrescriptionError
from components.inputs import File

URL = "http://44.200.24.23/rxs_extractor/upload-prescription"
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


def extract(file: File) -> Prescription:
    """Extract the prescription from the pdf.

    :param data: Bytes or base64 encoded string
    :returns: Extracted prescription
    :raises PrescriptionError: If the prescription could not be extracted
    """
    if not is_available():
        raise PrescriptionError("Prescription extraction server is not available")

    try:
        response = requests.post(
            URL,
            files={
                "prescription_file": (
                    file["name"],
                    io.BytesIO(base64.b64decode(file["data"])),
                    file["type"],
                )
            },
            timeout=EXTRACTION_TIMEOUT.total_seconds(),
        )
        response.raise_for_status()
    except Exception as e:
        raise PrescriptionError(response.text) from e

    try:
        json = response.json()
    except requests.exceptions.JSONDecodeError as e:
        raise PrescriptionError(
            f"Invalid JSON response from the server: {response.text}"
        ) from e

    if "error" in json:
        raise PrescriptionError(json["error"])

    """
    Example response:
    {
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
        "PDF": base64.b64encode(data).decode(),
        "Image2TextScore": 90,
    }
    """

    try:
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
                    quantity=int(medicine["Quantity"]),
                    refills=int(medicine["Refills"]),
                    days=int(medicine["Days"]),
                    route=medicine["Route"],
                    start_date=_parse_date(medicine["Start-Date"]),
                    end_date=_parse_date(medicine["End-Date"]),
                )
                for medicine in medicines
            ],
            file=json["PDF"],
            img2txt_score=json["Image2TextScore"],
        )
    except Exception as e:
        raise PrescriptionError(
            "Unexpected JSON structure from the server response"
        ) from e


__all__ = [
    "Doctor",
    "Medicine",
    "Patient",
    "Prescription",
    "extract",
    "is_available",
]
