"""Prescription API."""

import base64
import json
import logging
import shutil
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import ClassVar

import dateutil.parser
from pydantic import (
    BaseModel,
    Field,
    field_validator,
)

from nutramate_ui_agent.api import storage
from nutramate_ui_agent.api.auth import get_client
from nutramate_ui_agent.api.exceptions import PrescriptionError
from nutramate_ui_agent.utils import is_testing
from nutramate_ui_agent.utils.constants import APP_DIR
from nutramate_ui_agent.utils.file import File
from nutramate_ui_agent.utils.image import image2pdf

from . import BASE_URL, USE_LLM, is_available, raise_for_status

__all__ = [
    "Prescription",
    "extract",
    "is_available",
]

URL = BASE_URL / "rxs_extractor" / "upload-prescription"

_MOCK_SAMPLE_PATH = APP_DIR / "assets" / "blank.pdf"

_DEFAULT_DATE = datetime(year=1970, month=1, day=1, tzinfo=UTC)
_EXTRACTION_TIMEOUT = timedelta(minutes=1)


logger = logging.getLogger(__name__)


class Doctor(BaseModel):
    """Doctor data."""

    title: str = Field(default="", alias="Title")
    first_name: str = Field(default="", alias="First-Name")
    last_name: str = Field(default="", alias="Last-Name")
    suffix: str = Field(default="", alias="Suffix")
    phone: str = Field(default="", alias="Phone")
    fax: str = Field(default="", alias="Fax")
    address: str = Field(default="", alias="Address")

    model_config = {
        "frozen": True,
        "extra": "allow",
    }


class Patient(BaseModel):
    """Patient data."""

    first_name: str = Field(default="", alias="First-Name")
    last_name: str = Field(default="", alias="Last-Name")
    phone: str = Field(default="", alias="Phone")
    gender: str = Field(default="", alias="Gender")
    date_of_birth: datetime = Field(default=_DEFAULT_DATE, alias="DOB")
    phn: str = Field(default="", alias="PHN")
    address: str = Field(default="", alias="Address")

    @field_validator("date_of_birth", mode="before")
    @classmethod
    def _parse_date(cls, value: object) -> object:
        if isinstance(value, str):
            return _parse_date(value)

        return value

    model_config = {
        "frozen": True,
        "extra": "allow",
    }


class Medicine(BaseModel):
    """Medicine data."""

    _DEFAULT_IS_SUBSTITUTION_ALLOWED: ClassVar[bool] = False
    _DEFAULT_IS_SPECIAL_CASE: ClassVar[bool] = False
    _DEFAULT_QUANTITY: ClassVar[int] = 1
    _DEFAULT_REFILLS: ClassVar[int] = 0
    _DEFAULT_DAYS: ClassVar[int] = 1

    is_substitution_allowed: bool = Field(
        default=_DEFAULT_IS_SUBSTITUTION_ALLOWED, alias="SubstitutionAllowed"
    )
    generic_name: str = Field(default="", alias="GenericName")
    brand_name: str = Field(default="", alias="BrandName")
    strength: str = Field(default="", alias="Strength")
    form: str = Field(default="", alias="Form")
    is_special_case: bool = Field(
        default=_DEFAULT_IS_SPECIAL_CASE, alias="Special_Case"
    )
    additional_action: str = Field(default="", alias="Additional_Action")
    sig_instruction: str = Field(default="", alias="Sig-Instruction")
    quantity: int = Field(default=_DEFAULT_QUANTITY, alias="Quantity")
    refills: int = Field(default=_DEFAULT_REFILLS, alias="Refills")
    days: int = Field(default=_DEFAULT_DAYS, alias="Days")
    route: str = Field(default="", alias="Route")
    start_date: datetime = Field(default=_DEFAULT_DATE, alias="Start-Date")
    end_date: datetime = Field(default=_DEFAULT_DATE, alias="End-Date")

    @field_validator("is_substitution_allowed", mode="before")
    @classmethod
    def _parse_is_substitution_allowed(cls, value: object) -> object:
        if value == "":
            return Medicine._DEFAULT_IS_SUBSTITUTION_ALLOWED

        return value

    @field_validator("is_special_case", mode="before")
    @classmethod
    def _parse_is_special_case(cls, value: object) -> object:
        if value == "":
            return Medicine._DEFAULT_IS_SPECIAL_CASE

        return value

    @field_validator("quantity", mode="before")
    @classmethod
    def _parse_quantity(cls, value: object) -> object:
        if value == "":
            return Medicine._DEFAULT_QUANTITY

        return value

    @field_validator("refills", mode="before")
    @classmethod
    def _parse_refills(cls, value: object) -> object:
        if value == "":
            return Medicine._DEFAULT_REFILLS

        return value

    @field_validator("days", mode="before")
    @classmethod
    def _parse_days(cls, value: object) -> object:
        if value == "":
            return Medicine._DEFAULT_DAYS

        return value

    @field_validator("start_date", "end_date", mode="before")
    @classmethod
    def _parse_date(cls, value: object) -> object:
        if isinstance(value, str):
            return _parse_date(value)

        return value

    model_config = {
        "frozen": True,
        "extra": "allow",
    }


class Prescription(BaseModel):
    """Prescription data."""

    doctor: Doctor = Field(default_factory=Doctor, alias="Doctor-Details")
    patient: Patient = Field(default_factory=Patient, alias="Patient-Details")
    medicines: list[Medicine] = Field(default=[], alias="Medicine-Details")

    file: File = Field(default_factory=File, exclude=True)
    corrected_file: File = Field(default_factory=File, exclude=True)

    model_config = {
        "extra": "allow",
    }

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
        doctor = changes.pop(
            "doctor",
            storage.Doctor.model_validate(self.doctor.model_dump(), by_name=True),
        )
        patient = changes.pop(
            "patient",
            storage.Patient.model_validate(self.patient.model_dump(), by_name=True),
        )

        def get_medicine_name_type(medicine: Medicine) -> storage.MedicineNameType:
            if (
                len(medicine.generic_name.split()) > 0
                and medicine.is_substitution_allowed
            ):
                return "Generic Name"

            return "Brand Name"

        medicines = changes.pop(
            "medicines",
            [
                storage.Medicine.model_validate(
                    m.model_dump(),
                    by_name=True,
                ).replace(
                    name_type=get_medicine_name_type(m),
                    dispense_in_pack_size=m.is_special_case,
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
            **{
                "Doctor-Details": doctor,
                "Patient-Details": patient,
                "Medicine-Details": medicines,
            },  # pyright: ignore[reportArgumentType]
            name=name,
            work_name=work_name,
            prescription_file=prescription_file,
            corrected_prescription_file=self.corrected_file,
            **changes,
        )


class Response(Prescription):
    message: str = Field(alias="AIAgent-Message")
    pdf: str = Field(alias="PDF")

    model_config = {
        "extra": "allow",
    }


def _parse_date(date: str | datetime) -> datetime:
    if isinstance(date, datetime):
        return date

    if len(date.strip()) == 0:
        return _DEFAULT_DATE

    return dateutil.parser.parse(date).replace(tzinfo=UTC)


_MOCK_PRESCRIPTION_JSON = {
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
            "SubstitutionAllowed": False,
            "GenericName": "",
            "BrandName": "Advil",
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
            "SubstitutionAllowed": True,
            "GenericName": "Acetaminophen",
            "BrandName": "Tylenol",
            "Strength": "325mg",
            "Form": "Tablet",
            "Special_Case": True,
            "Additional_Action": "Use with caution",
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


def _save(file: File, response_json: object, sample: bytes, work_name: str) -> None:
    path = storage.get_data_file_path(work_name, data_name=file.name)
    path.write_bytes(file.data)
    logger.info("Saved %s to %s", file.name, path)

    path = storage.get_sample_path(work_name, data_name=file.name)
    path.write_bytes(sample)
    logger.info("Saved sample to %s", path)

    path = _get_extraction_path(work_name, data_name=file.name)
    path.write_text(json.dumps(response_json, indent=4))
    logger.info("Saved extraction to %s", path)


def _get_new_file(work_name: str, file: File) -> File:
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

    return file.replace(name=name)


def get_empty(file: File, *, work_name: str) -> Prescription:
    """Get an empty prescription.

    :param file: The file object to get an empty prescription from
    :param work_name: The name of the work
    :returns: Empty prescription
    """
    data = image2pdf(file.data)

    return Prescription(
        file=file,
        corrected_file=File(
            name=storage.get_sample_path(work_name, data_name=file.name).name,
            size=len(data),
            type_="application/pdf",
            data=data,
        ),
    )


def extract(file: File, *, work_name: str, overwrite: bool = False) -> Prescription:
    """Extract the prescription from the pdf.

    :param file: The file object to extract a prescription from
    :param work_name: The name of the work
    :param overwrite: Whether to overwrite data if it already exists
    :returns: Extracted prescription
    :raises PrescriptionError: If the prescription could not be extracted
    :raises UnauthorizedError: If the client is unauthorized
    """
    if not overwrite:
        file = _get_new_file(work_name, file)

    sample_path = storage.get_sample_path(work_name, data_name=file.name)

    if is_testing():
        time.sleep(1)

        shutil.copyfile(_MOCK_SAMPLE_PATH, sample_path)

        _save(
            file,
            _MOCK_PRESCRIPTION_JSON,
            sample_path.read_bytes(),
            work_name,
        )

        return Prescription(
            **_MOCK_PRESCRIPTION_JSON,  # pyright: ignore[reportArgumentType]
            file=file,
            corrected_file=File(
                name=file.name,
                data=sample_path,
                size=sample_path.stat().st_size,
                type_="application/pdf",
            ),
        )

    if not is_available(URL):
        raise PrescriptionError("Server is temporarily not available.")

    logger.info("Sending file to the server for extraction: %s", file.name)

    response = get_client().post(
        str(URL),
        data={
            "use_llm": USE_LLM,
        },
        files={
            "prescription_file": (
                file.name,
                file.data,
                file.type_,
            )
        },
        timeout=_EXTRACTION_TIMEOUT.total_seconds(),
    )

    raise_for_status(response)

    response_json: dict[str, object] = response.json()
    success_response = Response.model_validate(response_json, by_alias=True)

    logger.info("AIAgent-Message: %s", success_response.message)

    try:
        response_json.pop("PDF", None)

        pdf = base64.b64decode(success_response.pdf)
        success_response.pdf = ""

        logger.debug("Server response: %s", response_json)

        success_response.file = file.replace(
            data=storage.get_data_file_path(work_name, data_name=file.name)
        )
        success_response.corrected_file = File(
            name=sample_path.name,
            size=len(pdf),
            data=sample_path,
            type_="application/pdf",
        )
    except Exception as e:
        raise RuntimeError(
            f"Unexpected JSON response from the server: {response_json}"
        ) from e
    else:
        _save(file, response_json, pdf, work_name)

    return success_response
