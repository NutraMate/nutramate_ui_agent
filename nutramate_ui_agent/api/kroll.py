"""Kroll API."""

import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal, get_args, override

from utils import RequiredMixin

from . import prescription


@dataclass(frozen=True)
class Doctor(prescription.Doctor, RequiredMixin):
    """Doctor for Kroll."""

    @override
    def required_fields(self) -> list[str]:
        return ["first_name", "last_name", "phone", "suffix"]


@dataclass(frozen=True)
class Patient(prescription.Patient, RequiredMixin):
    """Patient for Kroll."""

    @override
    def required_fields(self) -> list[str]:
        return ["first_name", "last_name", "phone"]


@dataclass(frozen=True)
class Medicine(prescription.Medicine, RequiredMixin):
    """Medicine for Kroll."""

    @override
    def required_fields(self) -> list[str]:
        return ["name", "strength", "form", "sig_instruction", "route"]

    dispense_in_pack_size: bool = False


_AdjudicationDecision = Literal["Ignore", "Fill Later", "Fill Now"]


@dataclass(frozen=True)
class Data:
    """Kroll data."""

    doctor: Doctor = field(default_factory=Doctor)
    patient: Patient = field(default_factory=Patient)
    medicines: list[Medicine] = field(default_factory=lambda: [Medicine()])
    prescription_date: datetime = field(default_factory=datetime.now)
    adjudication_decision: _AdjudicationDecision = get_args(_AdjudicationDecision)[0]
    prescription_file: str = ""
    """Base64 encoded prescription file."""

    def are_required_filled(self) -> bool:
        """Check if all required fields are filled.

        :return: True if all required fields are filled, False otherwise
        """
        return all(
            (
                self.doctor.are_required_filled(),
                self.patient.are_required_filled(),
                all(m.are_required_filled() for m in self.medicines),
            )
        )

    def get_adjudication_decision_options(self) -> tuple[str]:
        """Return the adjudication decision options.

        :return: The adjudication decision options
        """
        return get_args(_AdjudicationDecision)


def _date2str(date: datetime) -> str:
    return date.strftime("%d-%b-%Y")


def send(data: Data) -> None:
    """Send data to Kroll.

    :param data: Data to send
    """
    json = {
        "Doctor-Details": {
            "Title": data.doctor.title,
            "First-Name": data.doctor.first_name,
            "Last-Name": data.doctor.last_name,
            "Suffix": data.doctor.suffix,
            "Phone": data.doctor.phone,
            "Fax": data.doctor.fax,
            "Address": data.doctor.address,
        },
        "Patient-Details": {
            "First-Name": data.patient.first_name,
            "Last-Name": data.patient.last_name,
            "Phone": data.patient.phone,
            "Gender": data.patient.gender,
            "DOB": data.patient.date_of_birth,
            "PHN": data.patient.phn,
            "Address": data.patient.address,
        },
        "Medicine-Details": [
            {
                "Name": medicine.name,
                "Strength": medicine.strength,
                "Form": medicine.form,
                "Sig-Instruction": medicine.sig_instruction,
                "Quantity": medicine.quantity,
                "Refills": medicine.refills,
                "Days": medicine.days,
                "Route": medicine.route,
                "Special_Case": medicine.is_special_case,
                "Additional_Action": medicine.additional_action,
                "Disp_in_Pack_Size": medicine.dispense_in_pack_size,
            }
            for medicine in data.medicines
        ],
        "Prescription-Date": _date2str(data.prescription_date),
        "Judication-Decision": data.adjudication_decision,
        "Image-Path": "",
    }

    time.sleep(2)

    print(json)


__all__ = [
    "Data",
    "Doctor",
    "Medicine",
    "Patient",
    "send",
]
